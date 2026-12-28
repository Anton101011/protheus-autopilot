"""界面调用的接口（pywebview js_api）：每个公开方法返回可以转成 JSON 的值；出错返回 {'err': code, 'kw': {...}}，界面按 code 翻译。
四个任务各一个 Job，可以同时跑；后台线程每秒 tick()，state() 只返回最近一次的结果。"""
import base64
import ctypes
import json
import os
import re
import sys
import time
import traceback
from datetime import datetime, timedelta
from pathlib import Path

import openpyxl

import tasks
from engine import ai, cdp
from engine.history import History
from engine.jobs import Job, JobError, load_json, merged, save_json
from engine.mask import Masker
from engine.transfer_job import TransferJob

ROOT = Path(getattr(sys, '_MEIPASS', Path(__file__).resolve().parents[1]))
_U = ROOT / 'default_url.txt'   # 可选：登录网址，打包时带进 exe（不进仓库）
DEFAULT_URL = _U.read_text(encoding='utf-8').strip() if _U.exists() else 'about:blank'
PROMPTS = json.loads((ROOT / 'engine' / 'prompts.json').read_text(encoding='utf-8'))


def _lang():
    import locale
    loc = (locale.getlocale()[0] or '').lower()
    return 'zh' if loc.startswith(('zh', 'chinese')) else 'pt' if loc.startswith(('pt', 'portuguese')) else 'en'


def clip_get():
    """读剪贴板文字（Windows）。"""
    u = ctypes.windll.user32
    u.GetClipboardData.restype = ctypes.c_void_p
    ctypes.windll.kernel32.GlobalLock.restype = ctypes.c_void_p
    if not u.OpenClipboard(None):
        return ''
    try:
        h = u.GetClipboardData(13)          # CF_UNICODETEXT
        if not h:
            return ''
        p = ctypes.windll.kernel32.GlobalLock(ctypes.c_void_p(h))
        try:
            return ctypes.wstring_at(p)
        finally:
            ctypes.windll.kernel32.GlobalUnlock(ctypes.c_void_p(h))
    finally:
        u.CloseClipboard()


def clip_set(text):
    import subprocess
    subprocess.run(['clip.exe'], input=text.encode('utf-16-le'), check=True, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))


class Api:
    # 网页能调用的方法。pywebview 用 dir() 找接口，还会递归进公开属性（window 里的原生对象会偶尔卡死），所以 dir() 只给这些
    JS = ('state', 'pick', 'open_file', 'act', 'open', 'manual', 'settings', 'dashboard', 'history_q', 'export', 'snapshot', 'prompts',
          'prompt_modules', 'ask', 'clipboard')

    def __dir__(self):
        return list(self.JS)

    def __init__(self, appdir=None, desk=None):
        self.appdir = Path(appdir or os.environ.get('PA_APPDIR') or Path(os.environ.get('APPDATA', Path.home())) / 'ProtheusAutopilot')
        self.desk, self.url, self.window = Path(desk or Path.home() / 'Desktop'), DEFAULT_URL, None
        self.cfgfile = self.appdir / 'settings.json'
        self.cfg = load_json(self.cfgfile, {'lang': _lang(), 'browser': '', 'ai': {'provider': 'Anthropic (Claude)'}})
        self.browsers = cdp.find_browsers()
        if self.cfg['browser'] not in self.browsers:
            self.cfg['browser'] = next(iter(self.browsers), '')
        self.appdir.mkdir(parents=True, exist_ok=True)
        self.hist = History(self.appdir / 'history.db')
        self.jobs = {t.ID: (TransferJob(self) if t.ID == 'transfer' else Job(t, self)) for t in tasks.ALL}
        for j in self.jobs.values():
            j.restore()
        self.snap, self.brains, self.chat, self.msgs = {}, {}, [], []

    # ---------- 给 Job 用的上下文 ----------
    def save_cfg(self):
        save_json(self.cfgfile, self.cfg)

    def clip(self, text):
        clip_set(text)

    def clipboard(self, text):
        clip_set(text)
        return {'ok': True}

    def on_written(self, job, payload):
        """写回 Excel 之后，把这次运行的每行结果存进历史库（同一次运行覆盖更新）。"""
        started = datetime.fromtimestamp(getattr(job, 'started', None) or time.time()).strftime('%Y-%m-%d %H:%M:%S')
        if isinstance(job, TransferJob):
            from tasks.transfer import core
            rows = []
            for p in payload['people']:
                v = core.vstatus(payload['status'].get(p['reg'], {}))
                k = core.kind(v)
                rows.append((p['row'], p['reg'], k, 'ok' if k[0] in '✅➖' else 'mid' if k in ('⚠/❓待确认', '未查') else 'bad', v))
            self.hist.save_run('transfer', job.xlsx or job.state_['stem'], 'groups', started, _now(), rows)
            return
        res = merged(job.task, payload)
        rows = []
        for r, v in sorted(res.items()):
            v = (v.get('result') or v.get('check') or {}) if 'result' in v or 'check' in v else v
            code = v.get('status') or v.get('st') or ''
            rows.append((r, str(v.get('reg') or v.get('name') or ''), code, tasks.tier(job.task, code),
                         v.get('reason') or v.get('detail') or v.get('det') or ''))
        self.hist.save_run(job.task.ID, job.xlsx, job.parts[0]['mode'], started, _now(), rows)

    # ---------- 状态 ----------
    def tick(self):
        """后台线程每秒调用：各任务刷新进度、自动写回、存会话。"""
        for tid, j in self.jobs.items():
            try:
                self.snap[tid] = s = j.tick()
                if s.get('msg'):                       # 提示只给界面一次（tick 比界面拉取快也不丢）
                    self.msgs.append([tid, *s['msg']])
            except Exception:
                self._log()

    def state_of(self, tid):
        if tid not in self.snap:
            self.snap[tid] = s = self.jobs[tid].state()
            if s.get('msg'):
                self.msgs.append([tid, *s['msg']])
        return self.snap[tid]

    def state(self):
        return {'lang': self.cfg['lang'], 'browsers': list(self.browsers), 'browser': self.cfg['browser'],
                'ai': {'ready': bool(self.cfg['ai'].get('key')), 'provider': self.cfg['ai'].get('provider')},
                'tasks': {t.ID: self.state_of(t.ID) for t in tasks.ALL}, 'msgs': [self.msgs.pop(0) for _ in list(self.msgs)]}

    def _log(self):
        with open(self.appdir / 'error.log', 'a', encoding='utf-8') as f:
            f.write(f'--- {_now()}\n{traceback.format_exc()}\n')

    def _call(self, fn, *a, **kw):
        try:
            r = fn(*a, **kw)
            return {'ok': True, **(r if isinstance(r, dict) else {'value': r})}
        except JobError as e:
            return {'err': e.code, 'kw': {k: (str(v) if isinstance(v, Path) else v) for k, v in e.kw.items()}}
        except PermissionError as e:
            return {'err': 'locked', 'kw': {'p': Path(getattr(e, 'filename', '') or '').name}}
        except Exception as e:
            self._log()
            return {'err': 'internal', 'kw': {'e': str(e)[:300]}}

    # ---------- 文件 ----------
    def pick(self, tid=None):
        import webview
        r = self.window.create_file_dialog(webview.FileDialog.OPEN, file_types=('Excel (*.xlsx;*.xlsm)',))
        return self.open_file(r[0]) if r else {'err': 'cancel', 'kw': {}}

    def open_file(self, path, force=False):
        def go():
            t = tasks.detect(path)
            if not t:
                raise JobError('unknown', need='\n'.join(f"• {x.NAME[self.cfg['lang']]}: {', '.join(x.NEED)}" for x in tasks.ALL))
            j = self.jobs[t.ID]
            j.load(path, j.opts.get('start', 2), force) if t.ID == 'transfer' else j.load(path)
            self.brains.pop(t.ID, None)
            self.snap.pop(t.ID, None)
            return {'task': t.ID}
        return self._call(go)

    def act(self, tid, action, args=None):
        """动作分发。Job：set start card pause_all write copy paste log；
        调动另有 paste_table verify redo paste_result copy_script copy_filter cfg_set cfg_paste cfg_reset。"""
        j, a = self.jobs[tid], dict(args or {})
        r = self._act(j, tid, action, a)
        self.snap.pop(tid, None)                       # 动作之后马上给新状态
        return r

    def _act(self, j, tid, action, a):

        def go():
            if action == 'set':
                return j.set(**a)
            if action == 'start':
                return j.start(**({'arm': a.get('arm', True), 'force': a.get('force', False)} if tid != 'transfer' else {}))
            if action == 'card':
                return j.act(a['k'], a['a'])
            if action == 'pause_all':
                return [w.act('pause') if tid == 'transfer' else w.pause() for w in j.workers.values()] and None
            if action == 'write':
                r = j.write()
                return {'path': r[0], 'summary': r[1]} if r else None
            if action in ('copy', 'copy_script', 'copy_filter'):
                return self.clip({'copy': lambda: j.copy_part(a['k']), 'copy_script': lambda: j.copy_script(a['g']),
                                  'copy_filter': lambda: j.copy_filter(a['g'])}[action]())
            if action == 'paste':
                return j.paste_part(a['k'], a.get('text') or clip_get())
            if action == 'log':
                return {'log': j.log(a['k'])}
            if action == 'paste_table':
                return j.load_text(a.get('text') or clip_get(), a.get('start', 2), a.get('force', False))
            if action == 'paste_result':
                return {'info': j.paste_result(a.get('text') or clip_get())}
            if action == 'verify':
                return j.verify(**{k: a[k] for k in ('groups', 'regs', 'pending') if a.get(k)})
            if action == 'redo':
                return {'groups': j.redo(a.get('kinds', []), a.get('add', ''), a.get('ex', ''))}
            if action == 'cfg_set':
                return j.set_cfg(a['cfg'])
            if action == 'cfg_paste':
                try:
                    return j.set_cfg(json.loads(clip_get()))
                except ValueError:
                    raise JobError('bad_rules') from None
            if action == 'cfg_reset':
                from tasks.transfer import settings
                return j.set_cfg({**settings.DEFAULT, 'lang': j.cfg.get('lang', 'pt')})
            if action == 'reload':
                return self.open_file(j.xlsx, force=True) if j.xlsx else None
            raise JobError('unknown_action')
        return self._call(go)

    def open(self, path):
        os.startfile(path)
        return {'ok': True}

    def manual(self):
        lang = self.cfg['lang']
        f = next((d / f'manual_{lang}.html' for d in (ROOT / 'manual' / 'out', ROOT) if (d / f'manual_{lang}.html').exists()), None)
        return self.open(str(f)) if f else {'err': 'no_manual', 'kw': {}}

    def settings(self, new=None):
        """读 / 改设置（语言、浏览器、AI 服务）。key 用 DPAPI 加密保存，读出来只给是否已填。"""
        if new:
            a = new.get('ai')
            if a:
                key = a.get('key')
                self.cfg['ai'] = {**{k: (a.get(k) or '').strip() for k in ('provider', 'base_url', 'model')},
                                  'key': ai.protect(key.strip()) if key else self.cfg['ai'].get('key', '')}
            self.cfg.update({k: new[k] for k in ('lang', 'browser') if new.get(k)})
            self.save_cfg()
        a = self.cfg['ai']
        return {'lang': self.cfg['lang'], 'browser': self.cfg['browser'], 'browsers': list(self.browsers), 'providers': list(ai.PROVIDERS),
                'defaults': {k: v[1:] for k, v in ai.PROVIDERS.items()},
                'ai': {'provider': a.get('provider', ''), 'base_url': a.get('base_url', ''), 'model': a.get('model', ''), 'has_key': bool(a.get('key'))}}

    # ---------- 看板 / 历史 / 导出 / 快照 ----------
    def dashboard(self, f):
        s = self.hist.summary(f.get('since'), f.get('until'), f.get('task'))
        return {**s, 'runs': self.hist.runs(f.get('task'), f.get('since'), f.get('until'))[:200]}

    def history_q(self, f):
        k = f.get('kind', 'runs')
        if k == 'runs':
            return self.hist.runs(f.get('task'), f.get('since'), f.get('until'), f.get('q'))
        if k == 'results':
            return self.hist.results(int(f['run']))
        if k == 'search':
            return self.hist.search(f['q'].strip())
        return self.hist.snaps() if k == 'snaps' else self.hist.answers()

    def export(self, kind, payload, path=None):
        """kind = xlsx（{name, columns, rows}）| png（{dataurl}）| html（{html}）。没给 path 就弹另存为。"""
        if not path:
            import webview
            ext = {'xlsx': 'Excel (*.xlsx)', 'png': 'PNG (*.png)', 'html': 'HTML (*.html)'}[kind]
            r = self.window.create_file_dialog(webview.FileDialog.SAVE, save_filename=f"{payload.get('name') or 'export'}.{kind}", file_types=(ext,))
            if not r:
                return {'err': 'cancel', 'kw': {}}
            path = r if isinstance(r, str) else r[0]

        def go():
            if kind == 'xlsx':
                wb = openpyxl.Workbook()
                wb.active.append(payload['columns'])
                for row in payload['rows']:
                    wb.active.append(row)
                wb.save(path)
            elif kind == 'png':
                Path(path).write_bytes(base64.b64decode(payload['dataurl'].split(',', 1)[1]))
            else:
                Path(path).write_text(payload['html'], encoding='utf-8')
            return {'path': str(path)}
        return self._call(go)

    def snapshot(self, op, a=None):
        a = a or {}
        if op == 'save':
            return {'ok': True, 'id': self.hist.snap_save(a['name'], a['view'], a.get('filters', {}), a.get('data', {}), a.get('answer', ''))}
        if op == 'get':
            return self.hist.snap_get(int(a['id']))
        if op == 'del':
            self.hist.snap_del(int(a['id']))
        return self.hist.snaps()

    # ---------- 提示词 ----------
    def prompts(self, op, a):
        m = a['module']
        if op == 'save':
            self.hist.prompt_save(m, 'system', a['text'])
        elif op == 'activate':
            self.hist.prompt_activate(int(a['id']))
        elif op == 'versions':
            return self.hist.prompt_versions(m, 'system')
        return {'module': m, 'system': self.hist.prompt(m, 'system') or PROMPTS[m]['system'], 'default': PROMPTS[m]['system'], 'quick': PROMPTS[m]['quick']}

    def prompt_modules(self):
        return {m: {'quick': v['quick'], 'system': self.hist.prompt(m, 'system') or v['system']} for m, v in PROMPTS.items()}

    # ---------- AI ----------
    def masker(self, view=None):
        """要打码的姓名 = 现在载入的名单 + 历史库里出现过的 + 当前页面数据里像姓名的字段（历史页会带以前运行的人）。"""
        names = set(self.hist.names())
        for j in self.jobs.values():
            for d in (j.data if isinstance(j, Job) else (j.state_ or {}).get('people', [])) or []:
                names |= {str(d[k]) for k in ('name', 'nome') if d.get(k)}

        def walk(x, top=False):
            if isinstance(x, dict):
                for k, v in x.items():
                    if k in ('key', 'name', 'nome', 'first') and not (top and k == 'name') and isinstance(v, str) and re.search('[A-Za-z]{2}', v):
                        names.add(re.sub(r'^\d+\s*', '', v))     # first = "910000 ANA …"：去掉前面的工号
                    walk(v)
            elif isinstance(x, list):
                for v in x:
                    walk(v)
        walk(view or {}, top=True)                       # 顶层的 name 是页面名（history / dependentes），不是人名
        return Masker({n for n in names if n.strip()})

    def rows_for(self, tid, q):
        j = self.jobs.get(tid)
        if isinstance(j, Job) and j.data:
            return ai.row_context(q, merged(j.task, j.chunks()), j.data)
        if isinstance(j, TransferJob) and j.state_:
            st = j.state_['status']
            return ai.row_context(q, {p['row']: st.get(p['reg']) for p in j.state_['people']}, j.state_['people'])
        return ''

    def ask(self, view, q, module='general', draft=None):
        try:
            return self._ask(view, q, module, draft)
        except Exception as e:                       # 不能抛给界面：Promise 一 reject 就一直卡在「思考中」
            self._log()
            return {'err': 'internal', 'kw': {'e': str(e)[:300]}}

    def _ask(self, view, q, module, draft):
        """view = 界面登记的「这页在显示什么」。发出前全部脱敏；和手册、数据都对不上的问题不调用 AI。"""
        q = (q or '').strip()
        tid = module if module in self.jobs else None
        brain = self.brains.get(tid) or self.brains.setdefault(tid, ai.Brain(tid))
        rows = self.rows_for(tid, q) if tid else ''
        if not brain.gate(q, view, rows):
            return {'blocked': True, 'answer': '', 'sources': []}
        ctx, src = brain.context(q, view, rows)
        cfg = dict(self.cfg['ai'], key=ai.unprotect(self.cfg['ai'].get('key', '')))
        m = self.masker(view)
        extra = draft if draft is not None else self.prompts('get', {'module': module if module in PROMPTS else 'general'})['system']
        try:
            hist = [(m.mask(a), m.mask(b)) for a, b in self.chat[-4:]]
            out = m.unmask(ai.ask(cfg, m.mask(q), m.mask(ctx), self.cfg['lang'], hist, system=ai.system_prompt(self.cfg['lang'], extra)))
        except ai.AIError as e:
            return {'err': 'ai', 'kw': {'e': str(e)}}
        cited = [x for x in src if f"[{x['id']}]" in out] or src
        sources = [{'id': s['id'], 'title': s['title'], 'text': s['text']} for s in ([s for s in brain.secs if f"[{s['id']}]" in out] or list(cited))]
        if draft is None:
            self.chat.append((q, out))
            self.hist.answer_save(q, out, [s['title'] for s in sources], (view or {}).get('name', ''))
        return {'blocked': False, 'answer': out, 'sources': sources}

    def close(self):
        for j in self.jobs.values():
            try:
                j.close()
            except Exception:
                self._log()


def _now():
    return datetime.now().strftime('%Y-%m-%d %H:%M:%S')


def since(days):
    return (datetime.now() - timedelta(days=days)).strftime('%Y-%m-%d')
