"""批量调动页 · Transferências — 调动 v2 原样搬进来（分组 / 过滤器 / 一键脚本 / 核查 / 写回 / 补做 / 弹窗规则 / 流程步骤）。
每个脚本两个按钮：复制（和原来一样粘贴到控制台）或 注入到工具的浏览器。"""
import copy
import json
import os
import tkinter as tk
from datetime import datetime
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from engine.texts import LI, TT
from tasks.transfer import core, settings

F = ('Microsoft YaHei UI', 10)
FB = ('Microsoft YaHei UI', 11, 'bold')


def regs_of(text):
    return [x.zfill(6) for x in text.replace(',', ' ').split() if x.strip()]


class TransferPage:
    def __init__(self, parent, app):
        self.app, self.root = app, app.root
        self.cfg = settings.load()
        self.state = self.work = None
        body = ttk.Frame(parent)
        body.pack(fill='both', expand=True)
        left = ttk.Frame(body, padding=(0, 0, 12, 0))
        left.pack(side='left', fill='both', expand=True)
        right = ttk.Notebook(body, width=520)
        right.pack(side='left', fill='both')
        self.build_left(left)
        self.build_cfg(right)
        c = getattr(app, 'tp_cache', None)       # 切换语言重建界面时沿用，不重新读名单
        if c and c[0] == app.cfg['xlsx']:
            self.state, self.work = c[1], c[2]
            self.refresh()
            self.show_info(**c[3])
        elif app.cfg['xlsx'] and app.data:
            self.open_state(Path(app.cfg['xlsx']).stem, [p for p in app.data if p['row'] >= 2], app.cfg['xlsx'], None, 2)

    def t(self, k):
        return TT[k][LI[self.app.cfg['lang']]]

    @property
    def lang(self):   # 页面脚本只有中文 / 葡语
        return 'zh' if self.app.cfg['lang'] == 'zh' else 'pt'

    def build_left(self, left):
        r1 = ttk.Frame(left)
        r1.pack(anchor='w', pady=4)
        ttk.Button(r1, text=self.t('paste_tbl'), command=self.paste_table).pack(side='left')
        ttk.Label(r1, text=self.t('from_row')).pack(side='left', padx=(12, 2))
        self.start = tk.StringVar(value='2')
        ttk.Entry(r1, textvariable=self.start, width=5).pack(side='left')
        ttk.Label(r1, text=self.t('row_start')).pack(side='left', padx=2)
        self.info = ttk.Label(left, text='', foreground='#666', wraplength=720, font=F)
        self.info.pack(anchor='w', pady=(2, 8))
        ttk.Label(left, text=self.t('s2'), font=FB).pack(anchor='w')
        cols = ('g', 'rows', 'n', 'first', 'exec', 'ok', 'dis', 'no', 'q', 'none')
        self.tree = ttk.Treeview(left, columns=cols, show='headings', height=11, selectmode='extended')
        for c, h, w in zip(cols, self.t('cols'), [95, 65, 40, 170, 65, 85, 85, 85, 80, 80]):
            self.tree.heading(c, text=h)
            self.tree.column(c, width=w, anchor='w' if c == 'first' else 'center')
        self.tree.tag_configure('bad', background='#ffd7dc')
        self.tree.tag_configure('good', background='#d7f2dc')
        self.tree.pack(fill='both', expand=True, pady=4)
        r0 = ttk.Frame(left)
        r0.pack(anchor='w', fill='x')
        ttk.Label(r0, text=self.t('multi_hint'), foreground='#666').pack(side='left')
        ttk.Button(r0, text=self.t('all'), command=lambda: self.tree.selection_set(self.tree.get_children())).pack(side='left', padx=6)
        ttk.Button(r0, text=self.t('none'), command=lambda: self.tree.selection_set(())).pack(side='left')
        self.total = ttk.Label(r0, text='', font=F)
        self.total.pack(side='left', padx=12)
        r2 = ttk.Frame(left)
        r2.pack(anchor='w', fill='x', pady=4)
        ttk.Button(r2, text=self.t('copy_filter'), command=self.copy_filter).pack(side='left')
        ttk.Button(r2, text=self.t('copy_run'), command=self.copy_run).pack(side='left', padx=6)
        ttk.Button(r2, text='⚡ ' + self.app.t('inject'), command=lambda: self.copy_run(True)).pack(side='left')
        ttk.Label(r2, text=self.t('skip')).pack(side='left', padx=(12, 2))
        self.skip = tk.StringVar()
        ttk.Entry(r2, textvariable=self.skip, width=30).pack(side='left')
        ttk.Label(left, text=self.t('s3'), font=FB).pack(anchor='w', pady=(10, 0))
        r3 = ttk.Frame(left)
        r3.pack(anchor='w', pady=4)
        ttk.Button(r3, text=self.t('v_sel'), command=lambda: self.copy_verify(True)).pack(side='left')
        ttk.Button(r3, text=self.t('v_all'), command=lambda: self.copy_verify(False)).pack(side='left', padx=6)
        ttk.Button(r3, text=self.t('v_pending'), command=self.verify_pending).pack(side='left')
        self.vinject = tk.BooleanVar(value=False)
        ttk.Checkbutton(r3, text='⚡ ' + self.app.t('inject'), variable=self.vinject).pack(side='left', padx=8)
        r4 = ttk.Frame(left)
        r4.pack(anchor='w', pady=2)
        ttk.Label(r4, text=self.t('v_regs')).pack(side='left')
        self.vregs = tk.StringVar()
        ttk.Entry(r4, textvariable=self.vregs, width=48).pack(side='left')
        r5 = ttk.Frame(left)
        r5.pack(anchor='w', pady=4)
        tk.Button(r5, text=self.t('writeback'), command=self.writeback, font=FB, bg='#0a7d32', fg='white',
                  activebackground='#086528', activeforeground='white', relief='flat', padx=14).pack(side='left')
        ttk.Button(r5, text=self.t('redo'), command=self.redo).pack(side='left', padx=12)
        self.msg = ttk.Label(left, text='', foreground='#0a7d32', wraplength=720, font=F)
        self.msg.pack(anchor='w', pady=4)

    def build_cfg(self, nb):
        f = ttk.Frame(nb, padding=10)
        nb.add(f, text=self.t('tab_cfg'))
        ttk.Label(f, text=self.t('rules'), font=FB).pack(anchor='w')
        self.rtree = ttk.Treeview(f, columns=('re', 'act', 'desc'), show='headings', height=5)
        for c, h, w in zip(('re', 'act', 'desc'), self.t('rule_cols'), [200, 65, 200]):
            self.rtree.heading(c, text=h)
            self.rtree.column(c, width=w)
        self.rtree.pack(fill='x', pady=4)
        self.rtree.bind('<Double-1>', lambda e: self.edit_rule())
        rb = ttk.Frame(f)
        rb.pack(anchor='w')
        for i, (k, fn) in enumerate([('add', lambda: self.edit_rule(new=True)), ('edit', self.edit_rule), ('del', self.del_rule),
                                     ('imp', self.imp_rules), ('exp', self.exp_rules), ('reset', self.reset_cfg)]):
            ttk.Button(rb, text=self.t(k), command=fn).grid(row=i // 3, column=i % 3, padx=(0, 4), pady=1, sticky='we')
        ttk.Label(f, text=self.t('rule_hint'), foreground='#666', wraplength=380, font=('Microsoft YaHei UI', 9)).pack(anchor='w', pady=4)
        ttk.Label(f, text=self.t('steps'), font=FB).pack(anchor='w', pady=(10, 2))
        names, opts = self.t('step_names'), {self.t('auto'): 'auto', self.t('manual'): 'manual'}
        for k in settings.STEPS:
            r = ttk.Frame(f)
            r.pack(fill='x', pady=1)
            cb = ttk.Combobox(r, values=list(opts), state='disabled' if k == 'top' else 'readonly', width=13)
            cb.set(self.t(self.cfg['steps'][k]))
            cb.bind('<<ComboboxSelected>>', lambda e, k=k, cb=cb: self.set_step(k, opts[cb.get()]))
            cb.pack(side='right')
            ttk.Label(r, text=names[k], wraplength=250).pack(side='left')
        self.fill_rules()

    # ---------- 配置 ----------
    def save_cfg(self):
        settings.save(self.cfg)

    def set_step(self, k, v):
        self.cfg['steps'][k] = v
        self.save_cfg()

    def fill_rules(self):
        self.rtree.delete(*self.rtree.get_children())
        for i, r in enumerate(self.cfg['rules']):
            self.rtree.insert('', 'end', iid=str(i), values=(r['re'], r['action'], r['zh'] if self.lang == 'zh' else r['pt']))

    def edit_rule(self, new=False):
        sel = self.rtree.selection()
        if not new and not sel:
            return
        i = None if new else int(sel[0])
        r = dict(re='', action='yes', zh='', pt='') if new else dict(self.cfg['rules'][i])
        d = tk.Toplevel(self.root)
        d.title(self.t('rule_dlg'))
        d.transient(self.root)
        d.grab_set()
        vs = {}
        for k, lab in [('re', 'f_re'), ('action', 'f_act'), ('zh', 'f_zh'), ('pt', 'f_pt')]:
            ttk.Label(d, text=self.t(lab)).pack(anchor='w', padx=12, pady=(8, 0))
            vs[k] = tk.StringVar(value=r[k])
            w = ttk.Combobox(d, textvariable=vs[k], values=settings.ACTIONS, width=60) if k == 'action' else ttk.Entry(d, textvariable=vs[k], width=62)
            w.pack(padx=12)

        def ok():
            nr = {k: v.get().strip() for k, v in vs.items()}
            if not nr['re'] or not nr['action']:
                return messagebox.showerror(self.t('rule_dlg'), self.t('m_need_re'), parent=d)
            rules = list(self.cfg['rules'])
            if new:
                rules.append(nr)
            else:
                rules[i] = nr
            errs = settings.validate({'rules': rules})
            if errs:
                return messagebox.showerror(self.t('m_cfg_bad'), '\n'.join(errs), parent=d)
            self.cfg['rules'] = rules
            self.save_cfg()
            self.fill_rules()
            d.destroy()
        b = ttk.Frame(d)
        b.pack(pady=10)
        ttk.Button(b, text=self.t('ok'), command=ok).pack(side='left', padx=4)
        ttk.Button(b, text=self.t('cancel'), command=d.destroy).pack(side='left')

    def del_rule(self):
        sel = self.rtree.selection()
        if sel and messagebox.askyesno(self.t('del'), self.t('m_del_ask').format(x=self.cfg['rules'][int(sel[0])]['re'])):
            del self.cfg['rules'][int(sel[0])]
            self.save_cfg()
            self.fill_rules()

    def imp_rules(self):
        f = filedialog.askopenfilename(filetypes=[('JSON', '*.json')])
        if f:
            try:
                rules = settings.import_rules(f)
                errs = settings.validate({'rules': rules})
                if errs:
                    raise ValueError('\n'.join(errs))
            except Exception as e:
                return messagebox.showerror(self.t('m_read_fail'), str(e))
            self.cfg['rules'] = rules
            self.save_cfg()
            self.fill_rules()
            self.msg.configure(text=self.t('m_imp_ok').format(n=len(rules)))

    def exp_rules(self):
        f = filedialog.asksaveasfilename(defaultextension='.json', initialfile='protheus_rules.json', filetypes=[('JSON', '*.json')])
        if f:
            settings.export_rules(self.cfg, f)
            self.msg.configure(text=self.t('m_exp_ok').format(f=f))

    def reset_cfg(self):
        if messagebox.askyesno(self.t('reset'), self.t('m_reset_ask')):
            self.cfg = {**copy.deepcopy(settings.DEFAULT), 'lang': self.cfg['lang']}
            self.save_cfg()
            self.app.build()

    # ---------- 读名单 ----------
    def paste_table(self):
        try:
            header, people = core.load_pasted(self.root.clipboard_get())
            start = int(self.start.get())
        except Exception as e:
            return messagebox.showerror(self.t('m_read_fail'), f"{e}\n\n{self.t('m_paste_tip')}")
        people = [p for p in people if p['row'] >= start]
        self.open_state(f'lista_{datetime.now():%Y%m%d_%H%M}', people, src=None, header=header, start=start)

    def open_state(self, stem, people, src, header, start):
        if not people:
            return messagebox.showerror(self.t('m_read_fail'), self.t('m_empty'))
        bad = core.check(people)
        if bad and not messagebox.askyesno(self.t('m_bad_list'), '\n'.join(bad[:30]) + ('\n…' if len(bad) > 30 else '') + '\n\n' + self.t('m_bad_cont')):
            return
        groups = core.split(people)
        work = self.app.desk() / f'Transfer_{stem}'
        work.mkdir(exist_ok=True)
        sf = work / '状态_state.json'
        old = json.loads(sf.read_text(encoding='utf-8')) if sf.exists() else {}
        self.state = {'stem': stem, 'src': src, 'header': header, 'start': start, 'people': people,
                      'groups_of': {p['reg']: g for g, grp in enumerate(groups, 1) for p in grp},
                      'status': old.get('status', {}), 'redo_groups': old.get('redo_groups', {}), 'bad': bad}
        self.work = work
        try:
            for g in self.gids():   # 每组文件也存一份（多开浏览器时方便）
                self.write_group_files(g)
        except ValueError as e:
            messagebox.showerror(self.t('m_cfg_bad'), str(e))
        self.save()
        self.refresh()
        info = dict(n=len(people), a=people[0]['row'], b=people[-1]['row'], g=len(groups), last=len(groups[-1]), bad=len(bad), work=work)
        self.show_info(**info)
        self.app.tp_cache = (self.app.cfg['xlsx'], self.state, work, info)   # 切换语言时界面重建，名单和这行说明都沿用

    def show_info(self, bad, **kw):
        chk = self.t('m_chk_bad').format(n=bad) if bad else self.t('m_chk_ok')
        self.info.configure(foreground='#333', text=self.t('m_info').format(chk=chk, **kw))

    def gids(self):
        return sorted({*self.state['groups_of'].values(), *map(int, self.state.get('redo_groups', {}))})

    def write_group_files(self, g):
        grp = core.group_people(self.state, g)
        (self.work / f'G{g:02d}_1_过滤表达式_FILTRO.txt').write_text(core.filter_expr(grp), encoding='utf-8')
        (self.work / f'G{g:02d}_0_一键全流程_RUN.txt').write_text(core.run_script(g, grp, cfg=self.cfg, lang=self.lang), encoding='utf-8')

    def save(self):
        (self.work / '状态_state.json').write_text(json.dumps(self.state, ensure_ascii=False, indent=1), encoding='utf-8')

    def counts(self, grp):
        c = {k: 0 for k in core.SUM_COLS}
        for p in grp:
            s = self.state['status'].get(p['reg'], {})
            c['人数'] += 1
            c['已提交'] += s.get('exec', '').startswith('已提交')
            c[core.kind(core.vstatus(s))] += 1
        return c

    def refresh(self):
        keep = self.tree.selection()
        self.tree.delete(*self.tree.get_children())
        badregs = {b.split()[1] for b in self.state['bad']}
        redo = self.state.get('redo_groups', {})
        tot = {k: 0 for k in core.SUM_COLS}
        for g in self.gids():
            grp = core.group_people(self.state, g)
            c = self.counts(grp)
            if str(g) not in redo:   # 补做组的人已经算在原组里
                for k in tot:
                    tot[k] += c[k]
            warn = '⚠ ' if any(p['reg'] in badregs for p in grp) else ''
            tag = 'bad' if c['❌未转岗'] or c['⚠/❓待确认'] else 'good' if c['✅已转岗'] + c['➖离职不用转'] == c['人数'] else ''
            label = f"{warn}G{g}" + (f" {self.t('redo_tag')}" if str(g) in redo else '')
            rows = f"{grp[0]['row']}-{grp[-1]['row']}" if str(g) not in redo else '…'
            self.tree.insert('', 'end', iid=str(g), tags=(tag,), values=(
                label, rows, len(grp), f"{grp[0]['reg']} {grp[0]['name'][:26]}", *[c[k] or '' for k in core.SUM_COLS[1:]]))
        self.tree.selection_set([i for i in keep if self.tree.exists(i)])
        self.total.configure(text=self.t('total').format(n=tot['人数'], sub=tot['已提交'], ok=tot['✅已转岗'], dis=tot['➖离职不用转'],
                                                         no=tot['❌未转岗'], q=tot['⚠/❓待确认'], un=tot['未查']))

    # ---------- 复制 / 注入 ----------
    def give(self, js, path, inject):
        """inject=True：在工具的浏览器里运行；否则和原来一样复制到剪贴板。"""
        path.write_text(js, encoding='utf-8')
        if not inject:
            return self.app.clip(js, path) or True
        ok = self.app.inject(js)
        self.app.set_status(self.app.t('injected') if ok else self.app.t('inject_fail'), '#16A34A' if ok else '#D97706')
        return ok

    def sel(self, one=True):
        if not self.state:
            messagebox.showinfo(self.app.t('title'), self.t('m_load_first'))
            return None
        s = [int(i) for i in self.tree.selection()]
        if not s:
            messagebox.showinfo(self.app.t('title'), self.t('m_pick_one'))
            return None
        if one and len(s) > 1:
            messagebox.showinfo(self.app.t('title'), self.t('m_only_one'))
            return None
        return s

    def now(self):
        return f'{datetime.now():%H:%M:%S}'

    def copy_filter(self):
        s = self.sel()
        if s:
            g = s[0]
            grp = core.group_people(self.state, g)
            self.give(core.filter_expr(grp), self.work / f'G{g:02d}_1_过滤表达式_FILTRO.txt', False)
            self.msg.configure(text=self.t('m_filter_ok').format(g=g, n=len(grp), t=self.now()))

    def copy_run(self, inject=False):
        s = self.sel()
        if not s:
            return
        g = s[0]
        grp = core.group_people(self.state, g)
        skip = regs_of(self.skip.get())
        notin = [x for x in skip if x not in {p['reg'] for p in grp}]
        if notin and not messagebox.askyesno(self.t('m_skip_title'), self.t('m_skip_not').format(x=' '.join(notin), g=g)):
            return
        done = [p['reg'] for p in grp if self.state['status'].get(p['reg'], {}).get('exec', '').startswith('已提交')]
        if done and not messagebox.askyesno(self.t('m_sub_title'), self.t('m_sub_ask').format(g=g, n=len(done), x=' '.join(done))):
            return
        try:
            js = core.run_script(g, grp, skip, cfg=self.cfg, lang=self.lang)
        except ValueError as e:
            return messagebox.showerror(self.t('m_cfg_bad'), str(e))
        if self.give(js, self.work / f'G{g:02d}_0_一键全流程_RUN.txt', inject) and not inject:
            sk = self.t('m_run_sk').format(x=' '.join(skip)) if skip else ''
            self.msg.configure(text=self.t('m_run_ok').format(g=g, sk=sk, t=self.now()))

    def copy_people_verify(self, people):
        if not people:
            return messagebox.showinfo(self.app.t('title'), self.t('m_nobody'))
        gs = sorted({self.state['groups_of'][p['reg']] for p in people})
        if self.give(core.verify_script(people, self.state['groups_of'], lang=self.lang), self.work / '00_核查脚本_VERIFY.txt', self.vinject.get()):
            self.msg.configure(text=self.t('m_v_ok').format(n=len(people), gs=', '.join(map(str, gs))))

    def copy_verify(self, selected):
        if not self.state:
            return messagebox.showinfo(self.app.t('title'), self.t('m_load_first'))
        want = regs_of(self.vregs.get())
        if want:
            byreg = {p['reg']: p for p in self.state['people']}
            miss = [x for x in want if x not in byreg]
            if miss and not messagebox.askyesno(self.t('m_not_in_title'), self.t('m_not_in').format(x=' '.join(miss))):
                return
            people = [byreg[x] for x in dict.fromkeys(want) if x in byreg]
        elif selected:
            s = self.sel(one=False)
            if not s:
                return
            people = list({p['reg']: p for g in sorted(s) for p in core.group_people(self.state, g)}.values())
        else:
            people = self.state['people']
        self.copy_people_verify(people)

    def verify_pending(self):
        if not self.state:
            return messagebox.showinfo(self.app.t('title'), self.t('m_load_first'))
        c = core.redo_candidates(self.state)
        people = c.get('⚠成本中心不符', []) + c.get('❓待确认', [])
        if not people:
            return messagebox.showinfo(self.app.t('title'), self.t('m_pending_none'))
        self.copy_people_verify(people)

    # ---------- 补做 ----------
    def redo(self):
        if not self.state:
            return messagebox.showinfo(self.app.t('title'), self.t('m_load_first'))
        cand = core.redo_candidates(self.state)
        if not cand:
            return messagebox.showinfo(self.app.t('title'), self.t('m_redo_none'))
        d = tk.Toplevel(self.root)
        d.title(self.t('redo_title'))
        d.transient(self.root)
        d.grab_set()
        ttk.Label(d, text=self.t('redo_hint'), font=FB).pack(anchor='w', padx=12, pady=(10, 4))
        names, vs = self.t('kinds'), {}
        for k, ps in cand.items():
            vs[k] = tk.BooleanVar(value=k.startswith('❌'))
            ttk.Checkbutton(d, text=f'{names[k]}  ({len(ps)})', variable=vs[k]).pack(anchor='w', padx=20)
        add, ex = tk.StringVar(), tk.StringVar()
        for lab, v in [('redo_add', add), ('redo_ex', ex)]:
            ttk.Label(d, text=self.t(lab)).pack(anchor='w', padx=12, pady=(8, 0))
            ttk.Entry(d, textvariable=v, width=60).pack(padx=12)

        def ok():
            want = {p['reg'] for k, ps in cand.items() if vs[k].get() for p in ps} | set(regs_of(add.get()))
            want -= set(regs_of(ex.get()))
            want -= {p['reg'] for p in self.state['people'] if core.vstatus(self.state['status'].get(p['reg'], {})).startswith('✅')}
            people = [p for p in self.state['people'] if p['reg'] in want]
            if not people:
                return messagebox.showinfo(self.app.t('title'), self.t('m_nobody'), parent=d)
            new = core.make_redo_groups(self.state, people)
            try:
                for g in new:
                    self.write_group_files(g)
            except ValueError as e:
                messagebox.showerror(self.t('m_cfg_bad'), str(e), parent=d)
            self.save()
            self.refresh()
            self.tree.selection_set([str(g) for g in new])
            self.msg.configure(text=self.t('m_redo_ok').format(gs=' '.join(f'G{g}' for g in new), n=len(people)))
            d.destroy()
        b = ttk.Frame(d)
        b.pack(pady=10)
        ttk.Button(b, text=self.t('ok'), command=ok).pack(side='left', padx=4)
        ttk.Button(b, text=self.t('cancel'), command=d.destroy).pack(side='left')

    # ---------- 写回 ----------
    def writeback(self):
        if not self.state:
            return messagebox.showinfo(self.app.t('title'), self.t('m_load_first'))
        try:
            info = core.merge_result(self.state, self.root.clipboard_get())
        except Exception as e:
            return messagebox.showerror(self.t('m_paste_fail'), f"{e}\n\n{self.t('m_paste_how')}")
        self.save()
        self.refresh()
        out = self.work / f"{self.state['stem']}_状态.xlsx"
        self.msg.configure(text=self.t('m_writing').format(i=info), foreground='#c98b10')
        self.root.update()
        try:
            core.write_excel(self.state, out)
        except PermissionError:
            self.msg.configure(text='', foreground='#0a7d32')
            return messagebox.showerror(self.t('m_locked_title'), self.t('m_locked').format(f=out.name))
        self.msg.configure(text=self.t('m_wb_ok').format(i=info, f=out.name, t=self.now()), foreground='#0a7d32')
        if messagebox.askyesno(self.t('m_wb_title'), self.t('m_wb_open').format(i=info, f=out)):
            os.startfile(out)
