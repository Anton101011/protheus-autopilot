"""Protheus 自动驾驶 · Autopilot — 选 Excel（自动认流程）→ 工具自己开浏览器、注入脚本、多窗口分活、卡住跳过、断点续跑 → 汇总 Excel；右侧 AI 助手。"""
import json
import os
import queue
import subprocess
import sys
import threading
import time
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox

import ttkbootstrap as tb

import tasks
from engine import ai, cdp, runner
from engine.queue import Queue
from engine.texts import LANGS, LI, TX

RES = Path(getattr(sys, '_MEIPASS', Path(__file__).resolve().parent))
_U = RES / 'default_url.txt'   # 可选：登录网址，打包时带进 exe（不进仓库）
DEFAULT_URL = _U.read_text(encoding='utf-8').strip() if _U.exists() else 'about:blank'
APPDIR = Path(os.environ.get('PA_APPDIR') or Path(os.environ.get('APPDATA', Path.home())) / 'ProtheusAutopilot')
CFG, SESSION, DESK = APPDIR / 'settings.json', APPDIR / 'session.json', Path.home() / 'Desktop'
PORT = 9500                      # 9500+窗口号（旧的请假 / 家属工具用 9300+ / 9400+，可以同时开）
BG, CARD, LINE, INK, MUTED = '#F5F7FB', '#FFFFFF', '#E6E9F0', '#0F172A', '#64748B'
ACCENT, OK, WARN, BAD, SOFT = '#2563EB', '#16A34A', '#D97706', '#DC2626', '#EEF2FF'
UI = 'Microsoft YaHei UI'
F_T, F_H, F_B, F_S = (UI, 15, 'bold'), (UI, 11, 'bold'), (UI, 10), (UI, 9)
PILL = {'idle': MUTED, 'connecting': ACCENT, 'login': WARN, 'ready': OK, 'running': ACCENT,
        'paused': MUTED, 'stalled': BAD, 'stopped': WARN, 'done': OK, 'manual': OK}
TINT = {OK: '#DCFCE7', BAD: '#FEE2E2', WARN: '#FEF3C7', ACCENT: SOFT}
AUTOSAVE = 180                   # 运行中每 3 分钟自动写一次汇总 Excel


def load_json(p, base):
    try:
        return {**base, **json.loads(p.read_text(encoding='utf-8'))}
    except Exception:
        return base


def save_json(p, obj):
    APPDIR.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False), encoding='utf-8')


def to_clip(text, path):
    path.write_text(text, encoding='utf-8')
    subprocess.run(['powershell', '-NoProfile', '-Command', f"Get-Content -Raw -Encoding UTF8 -LiteralPath '{path}' | Set-Clipboard"],
                   check=True, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))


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
    """各窗口结果 → {行号: 结果}（请假录入另有 check，合在一起给 AI 看）。"""
    r = task.parse(chunks) if chunks else {}
    return {k: {'result': r[0].get(k), 'check': r[1].get(k)} for k in {*r[0], *r[1]}} if isinstance(r, tuple) else r


class App:
    clip = staticmethod(to_clip)

    def __init__(self, root):
        import locale
        self.root = root
        loc = (locale.getlocale()[0] or '').lower()
        self.cfg = load_json(CFG, {'lang': 'zh' if loc.startswith(('zh', 'chinese')) else 'pt' if loc.startswith(('pt', 'portuguese')) else 'en',
                                   'xlsx': '', 'browser': '', 'ai': {'provider': 'Anthropic (Claude)'}})
        self.browsers = cdp.find_browsers()
        self.task = self.data = self.queue = self.tp = self.ttab = None
        self.parts, self.workers, self.last, self.rt = [], {}, None, {}
        self.adv_open = self.ai_open = False
        self.hidden, self.cards = set(), {}
        self.wsig, self.wt, self.writing, self.wdone = None, time.time(), False, None
        self.chat, self.q, self.idx = [], queue.Queue(), None
        br = self.cfg['browser'] if self.cfg['browser'] in self.browsers else next(iter(self.browsers), '')
        self.vars = {k: tk.StringVar(value=d) for k, d in (('mode', ''), ('win', '4'), ('from', ''), ('to', ''), ('limit', ''), ('rows', ''), ('browser', br))}
        root.geometry('1320x860')
        root.minsize(1120, 720)
        root.configure(bg=BG)
        root.protocol('WM_DELETE_WINDOW', self.on_close)
        if self.cfg['xlsx'] and Path(self.cfg['xlsx']).exists() and self.load(self.cfg['xlsx'], quiet=True):
            s = load_json(SESSION, {})
            if s.get('xlsx') == self.cfg['xlsx'] and self.task.ID != 'transfer':
                self.parts, self.last = s.get('parts', []), s.get('last')
                self.queue = Queue.load(s['queue']) if s.get('queue') else None
                for k, v in s.get('vars', {}).items():
                    if k in self.vars and k != 'browser':
                        self.vars[k].set(v)
                for p in self.parts:
                    if p.get('started'):
                        self.start_worker(p, launch=False, arm=p.get('armed', True))     # 工具重开：连回还开着的浏览器
        self.build()
        self.tick()

    def t(self, k):
        return TX[k][LI[self.cfg['lang']]]

    def desk(self):
        return DESK

    def lab(self, parent, text, font=F_S, fg=MUTED, bg=CARD, **kw):
        return tk.Label(parent, text=text, font=font, fg=fg, bg=bg, **kw)

    def card(self, parent, **kw):
        return tk.Frame(parent, bg=CARD, highlightbackground=LINE, highlightthickness=1, **kw)

    def seg(self, parent, var, items, cmd=None):
        f = tk.Frame(parent, bg=CARD)
        for val, label in items:
            tb.Radiobutton(f, text=label, value=val, variable=var, bootstyle='primary-outline-toolbutton', command=cmd).pack(side='left')
        return f

    # ---------- 布局 ----------
    def build(self):
        for w in self.root.winfo_children():
            w.destroy()
        self.root.title(self.t('title'))
        top = tk.Frame(self.root, bg=CARD, highlightbackground=LINE, highlightthickness=1)
        top.pack(fill='x')
        try:
            self._logo = tk.PhotoImage(file=str(RES / 'icon.png')).subsample(7, 7)
            tk.Label(top, image=self._logo, bg=CARD).pack(side='left', padx=(22, 10), pady=10)
        except tk.TclError:
            pass
        tt = tk.Frame(top, bg=CARD)
        tt.pack(side='left', pady=10)
        self.lab(tt, self.t('title'), F_T, INK).pack(anchor='w')
        self.lab(tt, self.t('sub')).pack(anchor='w')
        if self.task:
            self.lab(top, f"{self.t('flow')}: {self.task.NAME[self.cfg['lang']]}", F_H, ACCENT, SOFT, padx=12, pady=4).pack(side='left', padx=18)
        rt = tk.Frame(top, bg=CARD)
        rt.pack(side='right', padx=22)
        tb.Button(rt, text='💬  ' + self.t('ai_t'), bootstyle='primary' if self.ai_open else 'primary-outline', command=self.toggle_ai).pack(side='right')
        tb.Button(rt, text='⚙', bootstyle='secondary-outline', width=3, command=self.settings).pack(side='right', padx=8)
        tb.Button(rt, text='?  ' + self.t('help'), bootstyle='secondary-outline', command=self.help).pack(side='right')
        lang = tk.StringVar(value=self.cfg['lang'])
        self.seg(rt, lang, list(LANGS.items()), lambda: self.set_lang(lang.get())).pack(side='right', padx=8)

        self.status = self.lab(self.root, self.t('ready'), bg=BG, anchor='w', padx=24, pady=5)
        self.status.pack(side='bottom', fill='x')
        flow = self.task and self.task.ID != 'transfer'
        if flow:
            self.build_footer()
        mid = tk.Frame(self.root, bg=BG)
        mid.pack(fill='both', expand=True)
        if self.ai_open:
            self.build_ai(mid)
        body = tk.Frame(mid, bg=BG)
        body.pack(side='left', fill='both', expand=True, padx=24, pady=(14, 0))
        if flow:
            st = self.lab(body, self.t('steps').format(page=self.task.PAGE), F_S, ACCENT, SOFT, anchor='w', justify='left', padx=14, pady=7)
            st.pack(fill='x', pady=(0, 12))
            st.bind('<Configure>', lambda e: st.configure(wraplength=e.width - 30))   # 窄了自动换行
        c = self.card(body, padx=20, pady=14)      # Excel + 运行设置
        c.pack(fill='x', pady=(0, 12))
        r1 = tk.Frame(c, bg=CARD)
        r1.pack(fill='x')
        tb.Button(r1, text=self.t('change' if self.data else 'pick'), bootstyle='secondary-outline' if self.data else 'primary',
                  command=self.pick).pack(side='left')
        info = tk.Frame(r1, bg=CARD)
        info.pack(side='left', padx=12)
        self.lab(info, Path(self.cfg['xlsx']).name if self.data else self.t('nofile'), F_H if self.data else F_B, INK if self.data else MUTED).pack(anchor='w')
        if self.task and self.task.ID == 'transfer':
            from ui.transfer_page import TransferPage
            self.tp = TransferPage(body, self)
            return
        self.tp = None
        if not flow:
            return
        if not self.task.PARALLEL:
            self.vars['win'].set('1')
        tb.Button(r1, text=self.t('start'), bootstyle='primary', width=10, command=self.start_all).pack(side='right')
        tb.Button(r1, text=self.t('open_b'), bootstyle='primary-outline', command=lambda: self.start_all(False)).pack(side='right', padx=(0, 8))
        d = self.data
        self.lab(info, self.t('stat').format(n=len(d), a=min(x['row'] for x in d), z=max(x['row'] for x in d))).pack(anchor='w')
        sel = self.selection(quiet=True)
        rng = self.t('adv_sel').format(n=len(sel)) if sel is not None and len(sel) != len(d) else self.t('adv_all').format(n=len(d))
        tb.Button(r1, text=f"{self.t('adv')}: {rng} {'▴' if self.adv_open else '▾'}", bootstyle='link', command=self.toggle_adv).pack(side='left')
        tk.Frame(c, bg=LINE, height=1).pack(fill='x', pady=12)
        r2, r3 = tk.Frame(c, bg=CARD), tk.Frame(c, bg=CARD)            # AI 面板开着时，浏览器选择放第二行
        r2.pack(fill='x')
        r3.pack(fill='x', pady=(8, 0) if self.ai_open else 0)
        segs = [('mode', [(m, self.t('m_' + m)) for m in self.task.MODES])]
        segs += [('win', [(str(i), f' {i} ') for i in range(1, 7)])] if self.task.PARALLEL else []
        for key, items in segs + [('browser', [(k, k.capitalize()) for k in self.browsers])]:
            row = r3 if key == 'browser' and self.ai_open else r2
            self.lab(row, self.t(key)).pack(side='left', padx=(0, 8))
            self.seg(row, self.vars[key], items).pack(side='left', padx=(0, 20))
        if self.adv_open:
            adv = tk.Frame(c, bg=BG, padx=12, pady=9)
            adv.pack(fill='x', pady=(12, 0))
            for k, w in (('from', 7), ('to', 7), ('limit', 6), ('rows', 30)):
                self.lab(adv, self.t(k), bg=BG).pack(side='left', padx=(0, 4))
                e = tb.Entry(adv, textvariable=self.vars[k], width=w)
                e.pack(side='left', padx=(0, 14))
                e.bind('<FocusOut>', lambda ev: self.build())
        grid = tk.Frame(body, bg=BG)
        grid.pack(fill='both', expand=True)
        if not self.parts:
            self.lab(grid, self.t('w_none'), F_B, MUTED, BG, wraplength=700).pack(pady=60)
        self.cards = {}
        cols = {1: 1, 2: 2, 4: 2}.get(len(self.parts), 3)      # 4 个窗口排 2×2
        for i, p in enumerate(self.parts):
            self.win_card(grid, p).grid(row=i // cols, column=i % cols, padx=(0, 12), pady=(0, 12), sticky='nsew')
        for i in range(cols):
            grid.columnconfigure(i, weight=1, uniform='w')
        self.refresh()

    def win_card(self, parent, p):
        c = self.card(parent, padx=16, pady=12)
        w = {'frame': c}
        hd = tk.Frame(c, bg=CARD)
        hd.pack(fill='x')
        self.lab(hd, self.t('w_t').format(k=p['k']), F_H, INK).pack(side='left')
        w['pill'] = self.lab(hd, '', F_S, padx=8, pady=1)
        w['pill'].pack(side='left', padx=10)
        mb = tb.Menubutton(hd, text='⋯', bootstyle='secondary-outline')
        m = tk.Menu(mb, tearoff=0, font=F_B)
        for k, fn in (('m_copy', self.copy_part), ('m_paste', self.paste_part), ('m_log', self.show_log)):
            m.add_command(label=self.t(k), command=lambda fn=fn: fn(p))
        mb['menu'] = m
        mb.pack(side='right')
        w['bar'] = tb.Progressbar(c, bootstyle='success', maximum=max(1, -(-self.n_sel() // len(self.parts))))   # 满 = 做完平均一份
        w['bar'].pack(fill='x', pady=(10, 6))
        for k in ('l1', 'l2'):
            w[k] = self.lab(c, '', F_B if k == 'l1' else F_S, INK if k == 'l1' else MUTED, anchor='w')
            w[k].pack(fill='x')
        bt = tk.Frame(c, bg=CARD)
        bt.pack(fill='x', pady=(8, 0))
        w['main'] = tb.Button(bt, bootstyle='primary', width=8)
        w['main'].pack(side='left')
        w['vis'] = tb.Button(bt, bootstyle='secondary-outline', width=10)
        w['vis'].pack(side='left', padx=8)
        self.cards[p['k']] = w
        return c

    def build_footer(self):
        bar = tk.Frame(self.root, bg=CARD, highlightbackground=LINE, highlightthickness=1)
        bar.pack(side='bottom', fill='x')
        f = tk.Frame(bar, bg=CARD)
        f.pack(fill='x', padx=24, pady=11)
        self.lab(f, self.t('total'), F_H, INK).pack(side='left')
        self.f_bar = tb.Progressbar(f, bootstyle='success-striped', length=260)
        self.f_bar.pack(side='left', padx=12)
        self.f_txt = self.lab(f, '', F_B, INK)
        self.f_txt.pack(side='left')
        tb.Button(f, text=self.t('write'), bootstyle='success', command=self.write).pack(side='right')
        if any(w.state in ('running', 'login', 'connecting', 'stalled') for w in self.workers.values()):
            tb.Button(f, text=self.t('pause_all'), bootstyle='secondary-outline',
                      command=lambda: [w.pause() for w in self.workers.values()]).pack(side='right', padx=10)
        if self.last:
            tb.Button(f, text=self.t('open'), bootstyle='secondary-outline', command=lambda: os.startfile(self.last[0])).pack(side='right', padx=10)
        self.f_cnt = self.lab(f, '', F_B)
        self.f_cnt.pack(side='right', padx=16)

    def build_ai(self, parent):
        d = tk.Frame(parent, bg=CARD, highlightbackground=LINE, highlightthickness=1, width=400)
        d.pack(side='right', fill='y')
        d.pack_propagate(False)
        self.lab(d, self.t('ai_t'), F_H, INK).pack(anchor='w', padx=18, pady=(14, 0))
        self.lab(d, self.t('ai_hint'), wraplength=360, justify='left').pack(anchor='w', padx=18, pady=(2, 8))
        qs = tk.Frame(d, bg=CARD)
        qs.pack(fill='x', padx=14)
        for q in self.t('ai_q'):
            tb.Button(qs, text=q, bootstyle='secondary-outline', command=lambda q=q: self.ask(q)).pack(fill='x', pady=2)
        ent = tk.Frame(d, bg=CARD)
        ent.pack(side='bottom', fill='x', padx=14, pady=14)
        e = tb.Entry(ent, font=F_B)
        e.pack(side='left', fill='x', expand=True)
        send = lambda *_: (self.ask(e.get()), e.delete(0, 'end'))  # noqa: E731
        e.bind('<Return>', send)
        tb.Button(ent, text=self.t('ai_send'), bootstyle='primary', command=send).pack(side='left', padx=(8, 0))
        self.chat_box = tk.Text(d, wrap='char' if self.cfg['lang'] == 'zh' else 'word', font=F_B, bg=CARD, fg=INK, relief='flat', padx=16, pady=8, spacing3=6)
        self.chat_box.pack(fill='both', expand=True)
        self.chat_box.tag_configure('me', foreground=ACCENT, font=(UI, 10, 'bold'))
        self.chat_box.tag_configure('err', foreground=BAD)
        self.render_chat()

    # ---------- 每秒刷新：只改文字/进度，不重建 ----------
    def tick(self):
        try:
            while True:
                i, item = self.q.get_nowait()
                self.chat[i] = item
                self.render_chat()
        except queue.Empty:
            pass
        self.refresh()
        self.autosave()
        self.root.after(1000, self.tick)

    def n_sel(self):
        return len(self.parts[0]['rows']) if self.parts else 0

    def refresh(self):
        if not self.task or self.task.ID == 'transfer':
            return
        done, cnt, now = set(), {'ok': 0, 'mid': 0, 'bad': 0}, time.time()
        for p in self.parts:
            w, card = self.workers.get(p['k']), self.cards.get(p['k'])
            if w and w.prog:
                p['res'], p['fin'], p['counts'], p['log'] = w.prog['json'], w.prog.get('fin', []), w.prog['counts'], w.log[-200:]
            if w:
                p['armed'], p['paused'] = w.armed, w.paused
                if w.page_url and self.cfg.get('url') != w.page_url:
                    self.cfg['url'] = w.page_url
                    save_json(CFG, self.cfg)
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
            if not card:
                continue
            col = PILL[st]
            card['pill'].configure(text=self.t('st_' + st).format(page=self.task.PAGE), fg=col, bg=TINT.get(col, '#F1F5F9'))
            card['frame'].configure(highlightbackground=col if st in ('done', 'stalled') else LINE)
            card['bar'].configure(value=len(mine))
            cur = (w.prog or {}).get('cur') if w and st in ('running', 'stalled') else None
            card['l1'].configure(text=f"{self.t('w_did').format(d=len(mine))}   ✅ {c['ok']}   ⚠ {c['mid']}   ❌ {c['bad']}")
            card['l2'].configure(text=self.t('w_cur').format(r=cur) if cur else '')
            act = 'b_open' if st in ('idle', 'manual') else 'b_go' if st == 'ready' or (st == 'login' and not w.armed) \
                else 'b_resume' if st in ('paused', 'stopped') else 'b_pause'
            card['main'].configure(text=self.t(act), state='disabled' if st == 'done' else 'normal', command=lambda p=p, a=act: self.act(p, a))
            if w and not w.tab and st != 'done':      # 浏览器关着：变成「打开浏览器」（只打开去登录）
                card['vis'].configure(text=self.t('open_b'), state='normal', command=lambda p=p: self.open_browser(p))
            else:
                card['vis'].configure(text=self.t('b_show' if p['k'] in self.hidden else 'b_hide'), state='normal' if w and w.tab else 'disabled',
                                      command=lambda p=p: self.toggle_vis(p))
        self.done_n = len(done)
        if hasattr(self, 'f_bar') and self.f_bar.winfo_exists():
            n = self.n_sel()
            self.f_bar.configure(maximum=max(1, n), value=len(done))
            eta = ''
            if any(w.state == 'running' for w in self.workers.values()):     # 剩余时间按总进度算一次
                t0, d0 = self.rt.setdefault('all', (now, len(done)))
                rate = (len(done) - d0) / max(1, now - t0)
                eta = '   ' + self.t('w_eta').format(e=mmss(now - t0), r=mmss((n - len(done)) / rate) if rate else '…')
            self.f_txt.configure(text=f'{len(done)}/{n}{eta}' if n else '')
            self.f_cnt.configure(text=f"✅ {cnt['ok']}   ⚠ {cnt['mid']}   ❌ {cnt['bad']}" if n else '')
        if self.parts and int(time.time()) % 5 == 0:
            self.save_session()

    # ---------- 动作 ----------
    def set_status(self, s, color=MUTED):
        self.status.configure(text=s, fg=color)

    def set_lang(self, lang):
        self.cfg['lang'] = lang
        save_json(CFG, self.cfg)
        self.build()

    def toggle_adv(self):
        self.adv_open = not self.adv_open
        self.build()

    def toggle_ai(self):
        self.ai_open = not self.ai_open
        self.build()

    def pick(self):
        p = filedialog.askopenfilename(filetypes=[('Excel', '*.xlsx *.xlsm')], initialdir=str(Path(self.cfg['xlsx']).parent) if self.cfg['xlsx'] else None)
        if p and self.load(p):
            for w in self.workers.values():
                w.stop()
            self.parts, self.last, self.workers, self.queue = [], None, {}, None
            self.save_session()
            self.build()

    def load(self, p, quiet=False):
        try:
            task = tasks.detect(p)
            if not task:
                raise ValueError(self.t('unknown') + '\n\n' + '\n'.join(f"• {t.NAME[self.cfg['lang']]}: {', '.join(t.NEED)}" for t in tasks.ALL))
            self.data = task.read(p)
        except Exception as e:
            self.data = None
            if not quiet:
                messagebox.showerror(self.t('title'), f'{p}\n\n{e}')
            return False
        if task is not self.task:
            self.vars['mode'].set(task.MODES[0])
            self.vars['win'].set('4' if task.PARALLEL else '1')
        self.task, self.idx, self.cfg['xlsx'] = task, None, p
        save_json(CFG, self.cfg)
        return True

    def selection(self, quiet=False):
        if not self.data:
            return None
        v = {k: x.get().strip() for k, x in self.vars.items()}
        try:
            num = {k: int(v[k]) if v[k] else None for k in ('from', 'to', 'limit')}
            rows = {int(x) for x in v['rows'].replace(',', ' ').replace('，', ' ').split()}
        except ValueError:
            return None if quiet else messagebox.showwarning(self.t('title'), self.t('bad_num'))
        sel = [d for d in self.data if (not rows or d['row'] in rows) and (num['from'] or 0) <= d['row'] <= (num['to'] or 10 ** 9)]
        return sel[:num['limit']] if num['limit'] else sel

    def start_all(self, arm=True):
        """arm=False：只打开浏览器等登录；arm=True：开始（还没开的先打开，就绪后马上跑）。"""
        if not self.data:
            return messagebox.showwarning(self.t('title'), self.t('no_xlsx'))
        sel = self.selection()
        if not sel:
            return sel is None or messagebox.showwarning(self.t('title'), self.t('none_sel').format(a=self.data[0]['row'], b=self.data[-1]['row']))
        mode, n = self.vars['mode'].get(), int(self.vars['win'].get()) if self.task.PARALLEL else 1
        rows = [d['row'] for d in sel]
        if [(p['rows'], p['mode']) for p in self.parts] != [(rows, mode)] * n:
            if any(p.get('fin') for p in self.parts) and not messagebox.askyesno(self.t('title'), self.t('regen')):
                return
            for w in self.workers.values():
                w.stop()
            self.workers, self.last, self.rt, self.parts = {}, None, {}, []
            self.queue = Queue(units(sel), 5 if self.task.PARALLEL else len(sel))   # 离职勾选：一次翻完整张表
            APPDIR.mkdir(parents=True, exist_ok=True)
            for k in range(1, n + 1):
                ns, path = f"_w{k}{'' if mode == self.task.MODES[0] else '_chk'}", APPDIR / f'script_w{k}.js'
                path.write_text(self.task.script(sel, mode, self.cfg['lang'], ns), encoding='utf-8')
                self.parts.append({'k': k, 'rows': rows, 'ns': ns, 'path': str(path), 'mode': mode, 'res': None, 'fin': []})
        if not self.browsers:
            messagebox.showwarning(self.t('title'), self.t('no_browser'))
        else:
            self.cfg['browser'] = self.vars['browser'].get()
            save_json(CFG, self.cfg)
            for p in self.parts:
                self.start_worker(p, arm=arm)
        self.save_session()
        self.build()

    def seed(self, p):
        return self.task.seed_js(p['res'], p['ns']) if p.get('res') else ''

    def open_browser(self, p):
        w = self.workers.get(p['k'])
        if w and w.is_alive():
            w.seed = self.seed(p)
            w.open_browser()
        else:
            self.start_worker(p, arm=False)

    def start_worker(self, p, launch=True, arm=True):
        w = self.workers.get(p['k'])
        if w and w.is_alive():
            w.seed = self.seed(p)
            w.reopen()
            return arm and (w.resume() if w.armed else w.go())
        exe = self.browsers.get(self.cfg.get('browser')) or next(iter(self.browsers.values()), None)
        if not exe:
            return
        self.queue = self.queue or Queue(units([d for d in self.data if d['row'] in set(p['rows'])]), 5 if self.task.PARALLEL else len(p['rows']))
        mode, task = p['mode'], self.task
        w = self.workers[p['k']] = runner.Worker(p['k'], Path(p['path']).read_text(encoding='utf-8'), None, exe, APPDIR / 'profiles' / f"{task.ID}_w{p['k']}",
                                                 PORT + p['k'], self.cfg.get('url') or DEFAULT_URL, launch=launch, armed=arm,
                                                 paused=p.get('paused', False) and not launch, seed=self.seed(p),
                                                 queue=self.queue, cmd_for=lambda rows: task.cmd(mode, rows))
        w.log = list(p.get('log') or [])
        w.start()
        p['started'], p['armed'] = True, arm

    def act(self, p, a):
        w = self.workers.get(p['k'])
        if a == 'b_pause' and w:
            w.pause()
        elif a == 'b_go' and w:
            w.go()
        else:
            self.start_worker(p)

    def toggle_vis(self, p):
        self.hidden ^= {p['k']}
        w = self.workers.get(p['k'])
        if w:
            (w.hide if p['k'] in self.hidden else w.show)()

    def copy_part(self, p):
        js = self.seed(p) + '\n' + Path(p['path']).read_text(encoding='utf-8') + '\n' + self.task.cmd(p['mode'], p['rows'])
        to_clip(js, APPDIR / 'clip.js')
        self.set_status('✓ ' + self.t('w_copied').format(k=p['k']), OK)

    def paste_part(self, p):
        try:
            s = self.root.clipboard_get().strip().strip("'")
            res = merged(self.task, [s])
        except Exception as e:
            return messagebox.showerror(self.t('title'), self.t('bad_json') + str(e))
        p['res'], p['fin'], p['counts'] = s, sorted(set(res) & set(p['rows'])), {}
        self.save_session()
        self.refresh()

    def show_log(self, p):
        w = tb.Toplevel(self.root)
        w.title(f"{self.t('m_log')} · {self.t('w_t').format(k=p['k'])}")
        w.geometry('560x420')
        tx = tk.Text(w, font=('Consolas', 10), relief='flat', padx=14, pady=10)
        w_ = self.workers.get(p['k'])
        tx.insert('1.0', '\n'.join(f'{t}  {e:<14} {d}' for t, e, d in (w_.log if w_ else p.get('log') or [])) or '—')
        tx.configure(state='disabled')
        tx.pack(fill='both', expand=True)

    def chunks(self):
        return [p['res'] for p in self.parts if p['res']]

    def out(self):
        return out_path(self.cfg['xlsx'], self.parts[0]['mode'] != self.task.MODES[0])

    def summary(self, counts):
        return ' · '.join(f'{k} {v}' for k, v in sorted(counts.items(), key=lambda x: -x[1]))

    def wb(self, chunks=None):
        return self.task.writeback(self.cfg['xlsx'], chunks or self.chunks(), self.parts[0]['mode'], self.cfg['lang'], self.out())

    def write(self):
        if not self.chunks():
            return messagebox.showwarning(self.t('title'), self.t('no_res'))
        try:
            counts = self.wb()
        except Exception as e:
            return messagebox.showerror(self.t('title'), f'{e}\n\nExcel?')
        self.last = (str(self.out()), self.summary(counts))
        self.save_session()
        self.build()
        self.set_status('✓ ' + self.t('written').format(p=self.out()) + '   ' + self.last[1], OK)

    def autosave(self):
        """运行中每 3 分钟、全部完成时后台写汇总 Excel（只在有新结果时）。被 Excel 占用 → 定时的只提示，最后一次弹窗重试。"""
        if not self.task or self.task.ID == 'transfer':
            return
        if self.wdone:
            final, out, err = self.wdone
            self.wdone, self.writing = None, False
            if err is None:
                first, self.last = self.last is None, out
                self.save_session()
                if first or final:
                    self.build()
                self.set_status('✓ ' + self.t('autosaved').format(t=time.strftime('%H:%M')) + '   ' + out[1], OK)
            else:
                self.wsig = None
                if final and messagebox.askretrycancel(self.t('title'), self.t('locked_final').format(p=self.out().name)):
                    self.wt = 0
                elif not final:
                    self.set_status('⚠ ' + self.t('locked'), WARN)
            return
        chunks, sig = self.chunks(), getattr(self, 'done_n', 0)
        if self.writing or not chunks or sig == self.wsig:
            return
        final = bool(self.parts) and self.queue is not None and not self.queue.left() and \
            all(w.state in ('done', 'paused', 'stopped') for w in self.workers.values())
        if not final and not ('running' in [w.state for w in self.workers.values()] and time.time() - self.wt >= AUTOSAVE):
            return
        self.writing, self.wsig, self.wt = True, sig, time.time()

        def job():
            try:
                self.wdone = (final, (str(self.out()), self.summary(self.wb(chunks))), None)
            except Exception as e:
                self.wdone = (final, None, e)
        threading.Thread(target=job, daemon=True).start()

    def on_close(self):
        """关软件 = 全部暂停（当前这条做完再停，浏览器留着），存好进度、写一次汇总再关。"""
        for w in self.workers.values():
            if w.armed and w.state != 'done' and not w.paused:
                w.pause()
        self.refresh()
        if self.task and self.task.ID != 'transfer' and self.chunks() and getattr(self, 'done_n', 0) != self.wsig and not self.writing:
            try:
                self.wb()
            except Exception:
                pass                          # Excel 开着写不进去：进度已存，下次再写
        self.save_session()
        for w in self.workers.values():
            w.stop()
        self.root.destroy()

    def save_session(self):
        save_json(SESSION, {'xlsx': self.cfg['xlsx'], 'parts': self.parts, 'last': self.last, 'queue': self.queue.state() if self.queue else None,
                            'vars': {k: v.get() for k, v in self.vars.items()}})

    def inject(self, js):
        """批量调动：在工具开的浏览器（端口 9500）里运行脚本；没开就先打开去登录。返回 True = 已运行。"""
        try:
            if not (self.ttab and self.ttab.alive()):
                self.ttab = cdp.Tab.attach(PORT)
            if not self.ttab:
                exe = self.browsers.get(self.cfg.get('browser')) or next(iter(self.browsers.values()))
                self.ttab = cdp.Tab.launch(exe, PORT, APPDIR / 'profiles' / 'transfer', self.cfg.get('url') or DEFAULT_URL)
                self.ttab.focus_emulation()
                return False
            self.ttab.eval(js)
            return True
        except Exception:
            return False

    # ---------- AI ----------
    def render_chat(self):
        if not self.ai_open:
            return
        b = self.chat_box
        b.configure(state='normal')
        b.delete('1.0', 'end')
        for who, text in self.chat:
            b.insert('end', (self.t('ai_you') if who == 'me' else 'AI') + '\n', 'me' if who == 'me' else '')
            b.insert('end', text + '\n\n', 'err' if who == 'err' else '')
        b.configure(state='disabled')
        b.see('end')

    def ask(self, q):
        q = q.strip()
        if not q:
            return
        cfg = dict(self.cfg['ai'], key=ai.unprotect(self.cfg['ai'].get('key', '')))
        if not cfg['key']:
            self.chat += [('me', q), ('err', self.t('ai_nokey'))]
            return self.render_chat()
        self.idx = self.idx or ai.Index(ai.chunks(ai.kb_text(self.task.ID if self.task else None)))
        res = merged(self.task, self.chunks()) if self.task and self.task.ID != 'transfer' else {}
        prog = [{'window': p['k'], 'done': len(p.get('fin') or []), 'counts': p.get('counts'),
                 'state': self.workers[p['k']].state if p['k'] in self.workers else None} for p in self.parts]
        ctx = '\n\n'.join(self.idx.search(q)) + '\n\nwindows: ' + json.dumps(prog, ensure_ascii=False) + '\n' + ai.row_context(q, res, self.data or [])
        hist = [(a[1], b[1]) for a, b in zip(self.chat[::2], self.chat[1::2]) if a[0] == 'me' and b[0] == 'ai'][-4:]
        self.chat += [('me', q), ('ai', self.t('ai_wait'))]
        i = len(self.chat) - 1      # 回答填回自己那一格
        self.render_chat()

        def job():
            try:
                self.q.put((i, ('ai', ai.ask(cfg, q, ctx, self.cfg['lang'], hist))))
            except Exception as e:
                self.q.put((i, ('err', str(e))))
        threading.Thread(target=job, daemon=True).start()

    def help(self):
        f = next((d / f"manual_{self.cfg['lang']}.html" for d in (RES / 'manual' / 'out', RES) if (d / f"manual_{self.cfg['lang']}.html").exists()), None)
        os.startfile(f) if f else messagebox.showwarning(self.t('title'), 'manual')

    def settings(self):
        w = tb.Toplevel(self.root)
        w.title(self.t('set_t'))
        w.geometry('560x330')
        f = tk.Frame(w, bg=CARD, padx=22, pady=18)
        f.pack(fill='both', expand=True)
        a = self.cfg['ai']
        v = {k: tk.StringVar(value=a.get(k, '')) for k in ('provider', 'base_url', 'model')}
        v['key'] = tk.StringVar(value=ai.unprotect(a.get('key', '')))

        def fill(_=None):
            _, base, model = ai.PROVIDERS[v['provider'].get()]
            v['base_url'].set(base)
            v['model'].set(model)
        for i, (k, lk) in enumerate((('provider', 'set_prov'), ('base_url', 'set_url'), ('model', 'set_model'), ('key', 'set_key'))):
            self.lab(f, self.t(lk)).grid(row=i, column=0, sticky='w', pady=5)
            e = tb.Combobox(f, textvariable=v[k], values=list(ai.PROVIDERS), state='readonly', width=44) if k == 'provider' else \
                tb.Entry(f, textvariable=v[k], width=46, show='•' if k == 'key' else '')
            e.grid(row=i, column=1, sticky='we', padx=(12, 0))
            if k == 'provider':
                e.bind('<<ComboboxSelected>>', fill)
        if not a.get('model'):
            fill()
        self.lab(f, self.t('set_note'), wraplength=500, justify='left').grid(row=4, column=0, columnspan=2, sticky='w', pady=(12, 10))

        def save():
            self.cfg['ai'] = {**{k: v[k].get().strip() for k in ('provider', 'base_url', 'model')}, 'key': ai.protect(v['key'].get().strip())}
            save_json(CFG, self.cfg)
            w.destroy()
        tb.Button(f, text=self.t('save'), bootstyle='primary', command=save).grid(row=5, column=1, sticky='e')


def selftest(outdir, files):
    """exe 自检：每个 Excel 认流程 → 读表 → 每种模式生成脚本 → 空结果写回 / 调动出脚本 → 知识库检索。"""
    out, lines = Path(outdir), []
    out.mkdir(parents=True, exist_ok=True)
    for f in files:
        t = tasks.detect(f)
        d = t.read(f)
        if t.ID == 'transfer':
            from tasks.transfer import core as tc
            st = {'people': d, 'groups_of': {p['reg']: 1 for p in d}, 'status': {}, 'src': str(f)}
            (out / 'transfer_run.js').write_text(tc.run_script(1, d[:20]) + tc.verify_script(d, st['groups_of']), encoding='utf-8')
            tc.write_excel(st, out / 'transfer_状态.xlsx')
        else:
            for m in t.MODES:
                (out / f'{t.ID}_{m}.js').write_text(t.script(d, m, 'pt', '_w1') + t.cmd(m, [x['row'] for x in d]), encoding='utf-8')
            t.writeback(f, ['{"results": {}}'], t.MODES[0], 'pt', out / f'{t.ID}_resultado.xlsx')
        lines.append(f'{t.ID}={len(d)}')
    hit = ai.Index(ai.chunks(ai.kb_text())).search('No Age Limit', 1)[0].split('\n')[0].strip('# ').replace(' ', '_')
    (out / 'selftest.txt').write_text(f"OK {' '.join(lines)} browsers={sorted(cdp.find_browsers())} kb={hit}", encoding='utf-8')


if __name__ == '__main__':
    if len(sys.argv) >= 3 and sys.argv[1] == '--selftest':
        selftest(sys.argv[2], sys.argv[3:])
    else:
        try:
            from ctypes import windll
            windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            pass
        root = tb.Window(themename='bootstrap-light')
        try:
            root.iconbitmap(str(RES / 'icon.ico'))
        except tk.TclError:
            pass
        App(root)
        try:
            import pyi_splash     # exe 启动画面：界面出来就关掉
            pyi_splash.close()
        except ImportError:
            pass
        root.mainloop()
