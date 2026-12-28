"""一个任务一个 Job（请假 / 家属 / 离职）：读 Excel → 开窗口（共享队列）→ 读进度 → 卡住跳过、断线续跑 → 自动写汇总 Excel → 存会话。
界面无关：界面每秒读 state()，动作调方法；出错抛 JobError(code)，界面按 code 翻译。"""
import json
import threading
import time
from pathlib import Path

import tasks
from engine import runner
from engine.queue import Queue

PORTS = {'afastamento': 9500, 'dependentes': 9510, 'rescisao': 9520, 'transfer': 9530}   # 每个任务自己的端口段，可同时跑
AUTOSAVE = 180                   # 运行中每 3 分钟自动写一次汇总 Excel


class JobError(Exception):
    def __init__(self, code, **kw):
        super().__init__(code)
        self.code, self.kw = code, kw


def load_json(p, base):
    try:
        return {**base, **json.loads(Path(p).read_text(encoding='utf-8'))}
    except Exception:
        return base


def save_json(p, obj):
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    Path(p).write_text(json.dumps(obj, ensure_ascii=False), encoding='utf-8')


def mmss(s):
    s = int(s)
    return f'{s // 3600}:{s // 60 % 60:02d}:{s % 60:02d}' if s >= 3600 else f'{s // 60}:{s % 60:02d}'


def out_path(xlsx, check):
    p = Path(xlsx)
    return p.with_name(p.stem + ('_复核' if check else '') + '_resultado.xlsx')


def units(sel):
    """同一员工（key）的几行连在一起算一个单位，分活时不拆开。"""
    out = []
    for d in sel:
        if out and out[-1][0] == d['key']:
            out[-1][1].append(d['row'])
        else:
            out.append((d['key'], [d['row']]))
    return [u for _, u in out]


def merged(task, chunks):
    """各窗口结果 → {行号: 结果}（请假录入另有 check，合在一起）。"""
    r = task.parse(chunks) if chunks else {}
    return {k: {'result': r[0].get(k), 'check': r[1].get(k)} for k in {*r[0], *r[1]}} if isinstance(r, tuple) else r


class Job:
    OPTS = {'mode': '', 'win': '4', 'from': '', 'to': '', 'limit': '', 'rows': ''}

    def __init__(self, task, ctx):
        """ctx：appdir、browsers {名: exe}、cfg（共享设置 dict，含 browser / url）、url（默认登录网址）、save_cfg()、on_written(job, counts)。"""
        self.task, self.ctx = task, ctx
        self.session = Path(ctx.appdir) / f'session_{task.ID}.json'
        self.xlsx, self.data, self.queue, self.last, self.started = '', None, None, None, None
        self.parts, self.workers, self.rt, self.hidden = [], {}, {}, set()
        self.opts = dict(self.OPTS, mode=task.MODES[0], win='4' if task.PARALLEL else '1')
        self.wsig, self.wt, self.writing, self.wdone, self.done_n, self.msg = None, time.time(), False, None, 0, None

    # ---------- 读 Excel / 会话 ----------
    def load(self, xlsx):
        self.data = self.task.read(xlsx)
        for w in self.workers.values():
            w.stop()
        self.xlsx, self.parts, self.workers, self.queue, self.last = str(xlsx), [], {}, None, None
        self.save()

    def restore(self):
        """工具重开：读会话，连回还开着的浏览器（不自己开新窗口，不自己开跑）。"""
        s = load_json(self.session, {})
        if not s.get('xlsx') or not Path(s['xlsx']).exists():
            return
        try:
            self.data = self.task.read(s['xlsx'])
        except Exception:
            return
        self.xlsx, self.parts, self.last, self.started = s['xlsx'], s.get('parts', []), s.get('last'), s.get('started')
        self.queue = Queue.load(s['queue']) if s.get('queue') else None
        self.opts.update({k: v for k, v in s.get('opts', {}).items() if k in self.OPTS})
        for p in self.parts:
            if p.get('started'):
                self.start_worker(p, launch=False, arm=p.get('armed', True))

    def save(self):
        save_json(self.session, {'xlsx': self.xlsx, 'parts': self.parts, 'last': self.last, 'opts': self.opts, 'started': self.started,
                                 'queue': self.queue.state() if self.queue else None})

    def set(self, **kw):
        self.opts.update({k: str(v) for k, v in kw.items() if k in self.OPTS})
        if not self.task.PARALLEL:
            self.opts['win'] = '1'

    def selection(self):
        if not self.data:
            return None
        v = {k: str(x).strip() for k, x in self.opts.items()}
        try:
            num = {k: int(v[k]) if v[k] else None for k in ('from', 'to', 'limit')}
            rows = {int(x) for x in v['rows'].replace(',', ' ').replace('，', ' ').split()}
        except ValueError:
            raise JobError('bad_num')
        sel = [d for d in self.data if (not rows or d['row'] in rows) and (num['from'] or 0) <= d['row'] <= (num['to'] or 10 ** 9)]
        return sel[:num['limit']] if num['limit'] else sel

    # ---------- 开窗口 / 动作 ----------
    def start(self, arm=True, force=False):
        """arm=False：只打开浏览器等登录；arm=True：开始。已有结果又改了范围 → JobError('regen')，确认后 force=True。"""
        if not self.data:
            raise JobError('no_xlsx')
        sel = self.selection()
        if not sel:
            raise JobError('none_sel', a=self.data[0]['row'], b=self.data[-1]['row'])
        mode, n = self.opts['mode'], int(self.opts['win']) if self.task.PARALLEL else 1
        rows = [d['row'] for d in sel]
        if [(p['rows'], p['mode']) for p in self.parts] != [(rows, mode)] * n:
            if any(p.get('fin') for p in self.parts) and not force:
                raise JobError('regen')
            for w in self.workers.values():
                w.stop()
            self.workers, self.last, self.rt, self.parts, self.started = {}, None, {}, [], time.time()
            self.queue = Queue(units(sel), 5 if self.task.PARALLEL else len(sel))   # 离职勾选：一次翻完整张表
            for k in range(1, n + 1):
                ns, path = f"_w{k}{'' if mode == self.task.MODES[0] else '_chk'}", Path(self.ctx.appdir) / f'script_{self.task.ID}_w{k}.js'
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(self.task.script(sel, mode, self.ctx.cfg['lang'], ns), encoding='utf-8')
                self.parts.append({'k': k, 'rows': rows, 'ns': ns, 'path': str(path), 'mode': mode, 'res': None, 'fin': []})
        if not self.ctx.browsers:
            raise JobError('no_browser')
        for p in self.parts:
            self.start_worker(p, arm=arm)
        self.save()

    def seed(self, p):
        return self.task.seed_js(p['res'], p['ns']) if p.get('res') else ''

    def start_worker(self, p, launch=True, arm=True):
        w = self.workers.get(p['k'])
        if w and w.is_alive():
            w.seed = self.seed(p)
            w.reopen()
            return arm and (w.resume() if w.armed else w.go())
        br = self.ctx.browsers
        exe = br.get(self.ctx.cfg.get('browser')) or next(iter(br.values()), None)
        if not exe:
            return
        self.queue = self.queue or Queue(units([d for d in self.data if d['row'] in set(p['rows'])]), 5 if self.task.PARALLEL else len(p['rows']))
        mode, task = p['mode'], self.task
        w = self.workers[p['k']] = runner.Worker(
            p['k'], Path(p['path']).read_text(encoding='utf-8'), None, exe, Path(self.ctx.appdir) / 'profiles' / f"{task.ID}_w{p['k']}",
            PORTS[task.ID] + p['k'], self.ctx.cfg.get('url') or self.ctx.url, launch=launch, armed=arm, paused=p.get('paused', False) and not launch,
            seed=self.seed(p), queue=self.queue, cmd_for=lambda rows: task.cmd(mode, rows))
        w.log = list(p.get('log') or [])
        w.start()
        p['started'], p['armed'] = True, arm

    def act(self, k, a):
        """a：open（只打开去登录）| go | pause | resume | hide | show。"""
        p, w = next(x for x in self.parts if x['k'] == int(k)), self.workers.get(int(k))
        if a == 'pause' and w:
            w.pause()
        elif a == 'go' and w:
            w.go()
        elif a in ('hide', 'show'):
            (self.hidden.add if a == 'hide' else self.hidden.discard)(p['k'])
            if w:
                (w.hide if a == 'hide' else w.show)()
        elif a == 'open' and w and w.is_alive():
            w.seed = self.seed(p)
            w.open_browser()
        else:
            self.start_worker(p, arm=a != 'open')

    def pause_all(self):
        for w in self.workers.values():
            w.pause()

    def copy_part(self, k):
        p = next(x for x in self.parts if x['k'] == int(k))
        return self.seed(p) + '\n' + Path(p['path']).read_text(encoding='utf-8') + '\n' + self.task.cmd(p['mode'], p['rows'])

    def paste_part(self, k, text):
        p, s = next(x for x in self.parts if x['k'] == int(k)), text.strip().strip("'")
        try:
            res = merged(self.task, [s])
        except Exception:
            raise JobError('bad_json')
        p['res'], p['fin'], p['counts'] = s, sorted(set(res) & set(p['rows'])), {}
        self.save()

    def log(self, k):
        w = self.workers.get(int(k))
        return w.log if w else next(x for x in self.parts if x['k'] == int(k)).get('log') or []

    # ---------- 写回 ----------
    def chunks(self):
        return [p['res'] for p in self.parts if p['res']]

    def out(self):
        return out_path(self.xlsx, self.parts[0]['mode'] != self.task.MODES[0])

    def wb(self, chunks=None):
        counts = self.task.writeback(self.xlsx, chunks or self.chunks(), self.parts[0]['mode'], self.ctx.cfg['lang'], self.out())
        self.ctx.on_written(self, chunks or self.chunks())
        return counts

    def write(self):
        if not self.chunks():
            raise JobError('no_res')
        counts = self.wb()
        self.last = (str(self.out()), ' · '.join(f'{k} {v}' for k, v in sorted(counts.items(), key=lambda x: -x[1])))
        self.save()
        return self.last

    def autosave(self):
        """运行中每 3 分钟、全部完成时后台写汇总 Excel（只在有新结果时）。被 Excel 占用 → 定时的只提示，最后一次让界面问重试。"""
        if self.wdone:
            final, out, err = self.wdone
            self.wdone, self.writing = None, False
            if err is None:
                self.last, self.msg = out, ('autosaved', {'t': time.strftime('%H:%M'), 's': out[1]})
                self.save()
            else:
                self.wsig, self.msg = None, ('locked_final' if final else 'locked', {'p': self.out().name})
            return
        chunks, sig = self.chunks(), self.done_n
        if self.writing or not chunks or sig == self.wsig:
            return
        final = bool(self.parts) and self.queue is not None and not self.queue.left() and \
            all(w.state in ('done', 'paused', 'stopped') for w in self.workers.values())
        if not final and not ('running' in [w.state for w in self.workers.values()] and time.time() - self.wt >= AUTOSAVE):
            return
        self.writing, self.wsig, self.wt = True, sig, time.time()

        def job():
            try:
                c = self.wb(chunks)
                self.wdone = (final, (str(self.out()), ' · '.join(f'{k} {v}' for k, v in sorted(c.items(), key=lambda x: -x[1]))), None)
            except Exception as e:
                self.wdone = (final, None, e)
        threading.Thread(target=job, daemon=True).start()

    # ---------- 每秒 ----------
    def tick(self):
        st = self.state()
        self.autosave()
        if self.parts and int(time.time()) % 5 == 0:
            self.save()
        return st

    def state(self):
        done, cnt, now, cards = set(), {'ok': 0, 'mid': 0, 'bad': 0}, time.time(), []
        for p in self.parts:
            w = self.workers.get(p['k'])
            if w and w.prog:
                p['res'], p['fin'], p['counts'], p['log'] = w.prog['json'], w.prog.get('fin', []), w.prog['counts'], w.log[-200:]
            if w:
                p['armed'], p['paused'] = w.armed, w.paused
                if w.page_url and self.ctx.cfg.get('url') != w.page_url:
                    self.ctx.cfg['url'] = w.page_url
                    self.ctx.save_cfg()
            mine = set(p.get('fin') or []) & set(p['rows'])
            done |= mine
            st = w.state if w else 'manual' if p['res'] else 'idle'
            if st == 'paused' and not w.tab and self.queue and not self.queue.left():
                st = 'done'
            c = {'ok': 0, 'mid': 0, 'bad': 0}
            for code, n in (p.get('counts') or {}).items():
                c[tasks.tier(self.task, code)] += n
            for k in cnt:
                cnt[k] += c[k]
            cards.append({'k': p['k'], 'st': st, 'did': len(mine), **c, 'cur': (w.prog or {}).get('cur') if w and st in ('running', 'stalled') else None,
                          'tab': bool(w and w.tab), 'hidden': p['k'] in self.hidden})
        self.done_n, n = len(done), len(self.parts[0]['rows']) if self.parts else 0
        eta = None
        if any(w.state == 'running' for w in self.workers.values()):
            t0, d0 = self.rt.setdefault('all', (now, len(done)))
            rate = (len(done) - d0) / max(1, now - t0)
            eta = [mmss(now - t0), mmss((n - len(done)) / rate) if rate else '…']
        for c in cards:
            c['share'] = -(-n // max(1, len(cards)))
        d, msg = self.data or [], self.msg
        self.msg = None
        return {'id': self.task.ID, 'xlsx': self.xlsx, 'n': len(d), 'rmin': d[0]['row'] if d else None, 'rmax': d[-1]['row'] if d else None,
                'modes': self.task.MODES, 'parallel': self.task.PARALLEL, 'page': self.task.PAGE, 'opts': self.opts,
                'sel': self._nsel(), 'cards': cards, 'total': {'done': len(done), 'n': n, **cnt, 'eta': eta}, 'last': self.last, 'msg': msg,
                'busy': any(w.state in ('running', 'login', 'connecting', 'stalled') for w in self.workers.values())}

    def _nsel(self):
        try:
            s = self.selection()
            return len(s) if s is not None else 0
        except JobError:
            return None

    def close(self):
        """关软件 = 全部暂停（当前这条做完再停，浏览器留着），存好进度、写一次汇总再关。"""
        for w in self.workers.values():
            if w.armed and w.state != 'done' and not w.paused:
                w.pause()
        self.state()
        if self.chunks() and self.done_n != self.wsig and not self.writing:
            try:
                self.wb()
            except Exception:
                pass                          # Excel 开着写不进去：进度已存，下次再写
        self.save()
        for w in self.workers.values():
            w.stop()
