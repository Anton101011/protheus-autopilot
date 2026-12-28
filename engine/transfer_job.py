"""批量调动 B 模式：每个窗口一个线程，按组领活 → 过滤器放进剪贴板、等你过滤 → 勾选表里看到这组的人才注入一键脚本 → 跑（Transfer of Processes
等你；弹窗停下等你点「继续」）→ 读 __run.json() → 回到主页面自动核查这组 → 写汇总 Excel → 下一组。业务脚本、规则、步骤和 v2 完全一样。"""
import json
import threading
import time
from datetime import datetime
from pathlib import Path

from engine import cdp
from engine.jobs import PORTS, JobError, load_json, save_json
from tasks.transfer import core, settings

PROBE_TAG = '/*probe*/'
RUN_STATE, V_STATE = 'window.__run ? __run.state() : null', 'window.__v ? __v.state() : null'
LOG_HOOK = ('if (!window.__logs) { window.__logs = []; const o = console.log; console.log = (...a) => { __logs.push(a.map(String).join(" "));'
            ' if (__logs.length > 200) __logs.shift(); o.apply(console, a); }; }')
LOGS = 'window.__logs ? __logs.slice(-5) : []'
KEYS = dict(zip(core.SUM_COLS, ['n', 'sub', 'ok', 'dis', 'no', 'q', 'none']))


def probe(regs):
    """勾选页（WA-TMSSELBR）开着吗、里面有几个这组的人；主页面（带 Registration 列的表格）开着吗。只读。"""
    return PROBE_TAG + f"""(() => {{ const regs = {json.dumps(regs)}, all = [];
  const walk = (n) => {{ for (const e of n.querySelectorAll('*')) {{ all.push(e); if (e.shadowRoot) walk(e.shadowRoot); }} }}; walk(document);
  const vis = (e) => {{ const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0; }};
  const text = (e) => (e.shadowRoot || e).textContent || '';
  const sel = all.find((e) => e.tagName === 'WA-TMSSELBR' && vis(e)), t = sel ? text(sel) : '';
  const main = !sel && all.some((e) => e.tagName === 'WA-TGRID' && vis(e) && /Registration|Matr[ií]cula/i.test(text(e)));
  return {{ sel: !!sel, hit: regs.filter((r) => t.includes(r)).length, main }}; }})()"""


def regs_of(text):
    return [x.zfill(6) for x in str(text or '').replace(',', ' ').split() if x.strip()]


class GroupWorker(threading.Thread):
    def __init__(self, job, k):
        super().__init__(daemon=True)
        self.job, self.k = job, k
        self.tab = self.g = self.phase = self.people = None
        self.state, self.stage, self.logs, self.quit, self.want_pause, self.open = 'connecting', '', [], False, False, True

    def run(self):
        while not self.quit:
            self.step()
            time.sleep(2)

    def ev(self, js):
        return self.tab.eval(js)

    def step(self):
        try:
            if not self.tab:
                if not self.open:
                    self.state = 'paused'
                    return
                self.tab = self.job.connect(self.k, launch=True)
                self.tab.focus_emulation()
            self._step()
        except (cdp.CDPError, OSError) as e:
            if self.tab and not self.tab.alive():         # 浏览器关了 → 暂停，没做完的组退回队列
                self.tab, self.open, self.state = None, False, 'paused'
                if self.phase in ('filter', 'run'):
                    self.job.release(self.k)
                    self.g = self.phase = None
            else:
                self.tab, self.stage = None, str(e)[:120]

    def _step(self):
        j = self.job
        if self.phase is None:
            if self.want_pause:
                self.state = 'paused'
                return
            if self.people is not None:
                self.phase = 'verify_wait'
                return self._step()
            self.g = j.take(self.k)
            if self.g is None:
                self.state = 'done'
                return
            self.phase, self.state = 'filter', 'need_filter'
            j.ctx.clip(core.filter_expr(core.group_people(j.state_, self.g)))
            return
        if self.phase == 'filter':
            if self.want_pause:
                j.release(self.k)
                self.g = self.phase = None
                self.state = 'paused'
                return
            grp = core.group_people(j.state_, self.g)
            p = self.ev(probe([x['reg'] for x in grp]))
            if not (p and p['sel'] and p['hit']):        # 过滤没做 / 做错了：一直等，绝不注入
                self.state = 'need_filter'
                return
            skip = j.skip_for(grp)
            self.ev(LOG_HOOK)
            self.ev(core.run_script(self.g, grp, skip, cfg=j.cfg, lang=j.lang, auto=False))
            self.ev(f'__run.start({{ skip: {json.dumps(skip)} }})')
            self.phase, self.state = 'run', 'running'
            return
        if self.phase == 'run':
            s = self.ev(RUN_STATE)
            if s and s['running']:
                self.state, self.stage = 'halted' if s['halted'] else 'top' if s['top'] else 'running', s['stage']
            elif s and s['stage'] == 'done':
                j.merge(self.ev('__run.json()'))
                self.phase = self.state = 'verify_wait'
            else:                                       # 脚本自己停了（人数不对、报错…）：停下给你看原因
                self.state, self.logs = 'stopped', self.ev(LOGS) or []
            return
        if self.phase == 'verify_wait':
            people = self.people if self.people is not None else core.group_people(j.state_, self.g)
            if not self.ev(probe([])).get('main'):
                self.state = 'verify_wait'
                return
            self.ev(LOG_HOOK)
            self.ev(core.verify_script(people, j.state_['groups_of'], lang=j.lang))
            self.ev('__v.start()')
            self.phase, self.state = 'verify', 'verifying'
            return
        if self.phase == 'verify':
            s = self.ev(V_STATE)
            if s and s['running']:
                return
            j.merge(self.ev('__v.json()'))
            if self.people is None:
                j.finish(self.g)
            self.g = self.phase = self.people = None

    def act(self, a):
        if a == 'pause':
            self.want_pause = True
        elif a == 'resume':
            self.want_pause, self.open = False, True
        elif a == 'open':
            self.open = True
        elif a == 'continue' and self.tab:
            if self.state == 'halted':
                self.ev('__y.resume()')
            elif self.state == 'stopped':
                self.phase = 'filter'                    # 你在页面上处理好了：重新过滤后再注入这组（已勾的会跳过）
            else:
                self.ev('window.__run && __run.next()')
        elif a == 'skip' and self.g is not None and self.phase in ('filter', 'run', None) and self.state != 'running':
            self.job.state_.setdefault('skipped_groups', []).append(self.g)
            self.job.release(self.k, back=False)
            self.g = self.phase = None
            self.job.save()
        elif a == 'refilter' and self.g is not None:
            self.job.ctx.clip(core.filter_expr(core.group_people(self.job.state_, self.g)))


class TransferJob:
    """界面无关。state_ 和 v2 的 状态_state.json 一样，另加 done_groups / skipped_groups。"""

    def __init__(self, ctx):
        self.ctx, self.cfg = ctx, settings.load()
        self.session = Path(ctx.appdir) / 'session_transfer.json'
        self.state_ = self.work = None
        self.xlsx, self.opts, self.workers, self.queue, self.assigned, self.lock = '', {'win': '1', 'skip': '', 'start': '2'}, {}, [], {}, threading.Lock()
        self.last = self.msg = None
        self.dirty = False

    @property
    def lang(self):          # 页面脚本只有中文 / 葡语
        return 'zh' if self.ctx.cfg['lang'] == 'zh' else 'pt'

    # ---------- 名单 ----------
    def load(self, xlsx, start=2, force=False):
        self.open(Path(xlsx).stem, [p for p in core.load_xlsx(xlsx, int(start))], str(xlsx), None, int(start), force)
        self.xlsx = str(xlsx)

    def load_text(self, text, start=2, force=False):
        try:
            header, people = core.load_pasted(text)
        except ValueError as e:
            raise JobError('read_fail', e=str(e))
        self.open(f'lista_{datetime.now():%Y%m%d_%H%M}', [p for p in people if p['row'] >= int(start)], None, header, int(start), force)
        self.xlsx = ''

    def open(self, stem, people, src, header, start, force):
        if not people:
            raise JobError('empty')
        bad = core.check(people)
        if bad and not force:
            raise JobError('bad_list', bad=bad[:30], n=len(bad))
        for w in self.workers.values():
            w.quit = True
        groups = core.split(people)
        self.work = Path(self.ctx.desk) / f'Transfer_{stem}'
        self.work.mkdir(parents=True, exist_ok=True)
        old = load_json(self.work / '状态_state.json', {})
        self.state_ = {'stem': stem, 'src': src, 'header': header, 'start': start, 'people': people,
                       'groups_of': {p['reg']: g for g, grp in enumerate(groups, 1) for p in grp}, 'bad': bad,
                       **{k: old.get(k, d) for k, d in (('status', {}), ('redo_groups', {}), ('done_groups', []), ('skipped_groups', []))}}
        self.workers, self.queue, self.assigned, self.opts['start'] = {}, [], {}, str(start)
        self.save()

    def restore(self):
        s = load_json(self.session, {})
        f = Path(s.get('state', ''))
        if s.get('state') and f.exists():
            self.state_, self.work, self.xlsx = json.loads(f.read_text(encoding='utf-8')), f.parent, s.get('xlsx', '')
            self.opts.update(s.get('opts', {}))

    def save(self):
        if self.state_:
            save_json(self.work / '状态_state.json', self.state_)
            save_json(self.session, {'state': str(self.work / '状态_state.json'), 'xlsx': self.xlsx, 'opts': self.opts})

    def set(self, **kw):
        self.opts.update({k: str(v) for k, v in kw.items() if k in self.opts})
        self.opts['win'] = str(min(3, max(1, int(self.opts['win'] or 1))))

    def gids(self):
        return sorted({*self.state_['groups_of'].values(), *map(int, self.state_.get('redo_groups', {}))})

    def skip_for(self, grp):
        """排除工号 + 这组里已经提交过的人（不重复提交）。"""
        mine, st = {p['reg'] for p in grp}, self.state_['status']
        return [r for r in dict.fromkeys(regs_of(self.opts['skip']) + [p['reg'] for p in grp if st.get(p['reg'], {}).get('exec', '').startswith('已提交')])
                if r in mine]

    # ---------- 组队列 ----------
    def start(self, run=True):
        if not self.state_:
            raise JobError('no_xlsx')
        if not self.ctx.browsers:
            raise JobError('no_browser')
        self.started = getattr(self, 'started', None) or time.time()
        skip = {*self.state_['done_groups'], *self.state_['skipped_groups'], *self.assigned.values()}
        self.queue = [g for g in self.gids() if g not in skip]
        for k in range(1, int(self.opts['win']) + 1):
            w = self.workers.get(k)
            if w and w.is_alive():
                w.act('resume')
                continue
            w = self.workers[k] = GroupWorker(self, k)
            if run:
                w.start()

    def take(self, k):
        with self.lock:
            g = self.queue.pop(0) if self.queue else None
            if g is not None:
                self.assigned[k] = g
            return g

    def release(self, k, back=True):
        with self.lock:
            g = self.assigned.pop(k, None)
            if g is not None and back:
                self.queue.insert(0, g)

    def finish(self, g):
        with self.lock:
            self.assigned = {k: x for k, x in self.assigned.items() if x != g}
            self.state_['done_groups'].append(g)
        self.write()

    def connect(self, k, launch):
        port = PORTS['transfer'] + k
        tab = cdp.Tab.attach(port)
        if not tab and launch:
            exe = self.ctx.browsers.get(self.ctx.cfg.get('browser')) or next(iter(self.ctx.browsers.values()))
            tab = cdp.Tab.launch(exe, port, Path(self.ctx.appdir) / 'profiles' / f'transfer_w{k}', self.ctx.cfg.get('url') or self.ctx.url)
        if not tab:
            raise cdp.CDPError('no browser')
        return tab

    def act(self, k, a):
        w = self.workers.get(int(k))
        if w:
            w.act(a)

    # ---------- 结果 ----------
    def merge(self, text):
        try:
            info = core.merge_result(self.state_, text)
        except (ValueError, TypeError, AttributeError):
            raise JobError('bad_json')
        self.save()
        return info

    def paste_result(self, text):
        info = self.merge(text.strip())
        self.write()
        return info

    def out(self):
        return self.work / f"{self.state_['stem']}_状态.xlsx"

    def write(self):
        try:
            core.write_excel(self.state_, self.out())
        except PermissionError:
            self.dirty, self.msg = True, ('locked', {'p': self.out().name})
            return None
        self.dirty, self.last = False, (str(self.out()), '')
        self.ctx.on_written(self, self.state_)
        return self.last

    def verify_people(self, groups=None, regs=None, pending=False):
        st = self.state_
        if pending:
            c = core.redo_candidates(st)
            return c.get('⚠成本中心不符', []) + c.get('❓待确认', [])
        if regs:
            by = {p['reg']: p for p in st['people']}
            return [by[x] for x in dict.fromkeys(regs_of(regs)) if x in by]
        return list({p['reg']: p for g in (groups or self.gids()) for p in core.group_people(st, int(g))}.values())

    def verify_script(self, **kw):
        return core.verify_script(self.verify_people(**kw), self.state_['groups_of'], lang=self.lang)

    def verify(self, **kw):
        """在窗口 1 里核查（主页面）；窗口在做组时不行。"""
        people = self.verify_people(**kw)
        if not people:
            raise JobError('nobody')
        w = self.workers.get(1)
        if not w or not w.is_alive():
            self.start()
            w = self.workers[1]
            w.want_pause = True                          # 只核查，不领新组
        if w.phase is not None:
            raise JobError('busy')
        w.people = people

    def redo(self, kinds, add='', ex=''):
        cand = core.redo_candidates(self.state_)
        want = {p['reg'] for k in kinds for p in cand.get(k, [])} | set(regs_of(add))
        want -= set(regs_of(ex)) | {p['reg'] for p in self.state_['people'] if core.vstatus(self.state_['status'].get(p['reg'], {})).startswith('✅')}
        people = [p for p in self.state_['people'] if p['reg'] in want]
        if not people:
            raise JobError('nobody')
        new = core.make_redo_groups(self.state_, people)
        self.queue += new
        self.save()
        return new

    def copy_script(self, g):
        grp = core.group_people(self.state_, int(g))
        return core.run_script(int(g), grp, self.skip_for(grp), cfg=self.cfg, lang=self.lang)

    def copy_filter(self, g):
        return core.filter_expr(core.group_people(self.state_, int(g)))

    def set_cfg(self, cfg):
        errs = settings.validate(cfg)
        if errs:
            raise JobError('cfg_bad', e='\n'.join(errs))
        self.cfg = settings._fix(cfg)
        settings.save(self.cfg)

    # ---------- 状态 ----------
    def tick(self):
        if self.dirty:
            self.write()
        return self.state()

    def state(self):
        st = self.state_
        if not st:
            return {'id': 'transfer', 'xlsx': '', 'n': 0, 'groups': [], 'cards': [], 'msg': None, 'opts': self.opts, 'cfg': self.cfg}
        badregs, redo, groups = {b.split()[1] for b in st['bad']}, st.get('redo_groups', {}), []
        tot = {v: 0 for v in KEYS.values()}
        now = {g: k for k, g in self.assigned.items()}
        for g in self.gids():
            grp = core.group_people(st, g)
            c = {v: 0 for v in KEYS.values()}
            for p in grp:
                s = st['status'].get(p['reg'], {})
                c['n'] += 1
                c['sub'] += s.get('exec', '').startswith('已提交')
                c[KEYS[core.kind(core.vstatus(s))]] += 1
            if str(g) not in redo:                         # 补做组的人已经算在原组里
                tot = {k: tot[k] + c[k] for k in tot}
            status = 'done' if g in st['done_groups'] else 'skipped' if g in st['skipped_groups'] else 'current' if g in now else 'queued'
            groups.append({'g': g, 'redo': str(g) in redo, 'rows': f"{grp[0]['row']}-{grp[-1]['row']}" if str(g) not in redo else '…',
                           'first': f"{grp[0]['reg']} {grp[0]['name'][:26]}", 'warn': any(p['reg'] in badregs for p in grp), 'status': status,
                           'win': now.get(g), **c})
        cards = [{'k': k, 'st': w.state, 'g': w.g, 'stage': w.stage, 'logs': w.logs, 'tab': bool(w.tab),
                  'rows': next((x['rows'] for x in groups if x['g'] == w.g), ''), 'n': next((x['n'] for x in groups if x['g'] == w.g), 0)}
                 for k, w in sorted(self.workers.items())]
        p, msg = st['people'], self.msg
        self.msg = None
        return {'id': 'transfer', 'xlsx': self.xlsx, 'n': len(p), 'opts': self.opts, 'groups': groups, 'cards': cards, 'total': tot, 'msg': msg,
                'last': self.last, 'work': str(self.work), 'cfg': self.cfg, 'bad': st['bad'][:30],
                'info': {'n': len(p), 'a': p[0]['row'], 'b': p[-1]['row'], 'g': len(st['groups_of'] and set(st['groups_of'].values())),
                         'bad': len(st['bad'])},
                'busy': any(w.state in ('running', 'top', 'halted', 'verifying') for w in self.workers.values())}

    def close(self):
        self.save()
        for w in self.workers.values():
            w.quit = True
