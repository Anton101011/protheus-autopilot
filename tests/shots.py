"""验收截图（设计 §9.2），全部假数据 → docs/acceptance/img/。
  python -m tests.shots            生成全部截图（界面 3 语言 × 8 种状态、假页面、结果 Excel、自检）
  python -m tests.shots --check    缺图或图小于 10 KB → 退出码 1
  python -m tests.shots --exe dist/ProtheusAutopilot.exe   只补 exe 自检截图"""
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
IMG = ROOT / 'docs' / 'acceptance' / 'img'
G = ROOT / 'tests' / 'golden'
LANGS = ['zh', 'pt', 'en']
UI = ['empty', 'detected', 'running', 'stalled', 'transfer', 'done', 'ai', 'settings']
PAGES = ['page_afastamento', 'page_dependentes', 'page_rescisao']
XL = ['excel_afastamento', 'excel_dependentes', 'excel_rescisao', 'excel_transfer']
EXPECTED = [f'ui_{lang}_{s}.png' for lang in LANGS for s in UI] + [f'{x}.png' for x in PAGES + XL] + ['selftest.png']
FONT = 'C:/Windows/Fonts/msyh.ttc'


class FakeWorker:
    """假窗口：只给界面看状态和进度，不开浏览器。"""
    def __init__(self, state, prog):
        self.state, self.prog, self.armed, self.paused, self.tab, self.page_url, self.log = state, prog, True, False, object(), None, []

    def __getattr__(self, name):          # pause / go / resume / stop / hide / show / reopen …：什么都不做
        return lambda *a, **k: True


def fake_dep_xlsx(path, n=96):
    import openpyxl
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(['SRA', 'Filial', 'Data Admissão'])
    for i in range(n):
        ws.append([f'PESSOA TESTE {i + 1:03d}', f'01{i % 7:02d}', ''])
    wb.save(path)
    return path


def grab(w, name):
    from PIL import ImageGrab
    w.update()
    time.sleep(0.5)
    w.update()
    x, y = w.winfo_rootx(), w.winfo_rooty()
    ImageGrab.grab((x, y, x + w.winfo_width(), y + w.winfo_height()), all_screens=True).save(IMG / name)


def ui_shots(tmp):
    os.environ['PA_APPDIR'] = str(tmp / 'appdir')
    try:
        from ctypes import windll
        windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass
    spec = importlib.util.spec_from_file_location('pa_app', ROOT / 'app.pyw')
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    m.DESK = tmp
    import ttkbootstrap as tb
    from engine.queue import Queue
    from tests.transfer.fixtures import make_xlsx
    dep = fake_dep_xlsx(tmp / 'Dependentes_dezembro.xlsx')
    trx = make_xlsx(tmp / 'Transferencias_lote.xlsx', 46)
    root = tb.Window(themename='bootstrap-light')
    root.geometry('1320x860+0+0')
    root.attributes('-topmost', True)
    for lang in LANGS:
        a = m.App(root)
        a.cfg['lang'] = lang
        a.task = a.data = None
        a.cfg['xlsx'] = ''
        a.build()
        grab(root, f'ui_{lang}_empty.png')
        a.load(str(dep))
        a.build()
        grab(root, f'ui_{lang}_detected.png')
        rows = [d['row'] for d in a.data]
        a.queue = Queue(m.units(a.data), 5)
        a.parts = [{'k': k, 'rows': rows, 'ns': f'_w{k}', 'path': '', 'mode': 'run', 'res': None, 'fin': []} for k in range(1, 5)]

        def feed(states, frac):
            a.workers = {}
            for k, st in enumerate(states, 1):
                mine = rows[k - 1::4]
                fin = mine[:int(len(mine) * frac)]
                ok = len(fin) - len(fin) // 6 - (1 if k == 3 else 0)
                counts = {'成功': max(0, ok - 2), '无需处理': 2, '待人工确认': len(fin) // 6, '失败': 1 if k == 3 else 0}
                a.workers[k] = FakeWorker(st, {'json': json.dumps({'results': {}}), 'fin': fin, 'counts': counts,
                                               'cur': mine[len(fin)] if len(fin) < len(mine) else None})
            a.rt = {'all': (time.time() - 1260, 0)}
            a.build()
            a.refresh()
        feed(['running'] * 4, 0.55)
        grab(root, f'ui_{lang}_running.png')
        feed(['running', 'stalled', 'running', 'paused'], 0.7)
        grab(root, f'ui_{lang}_stalled.png')
        feed(['done'] * 4, 1.0)
        a.queue = Queue([], 5)
        a.last = (str(tmp / 'Dependentes_dezembro_resultado.xlsx'), '成功 70 · 无需处理 8 · 待人工确认 14 · 失败 4')
        a.build()
        a.refresh()
        grab(root, f'ui_{lang}_done.png')
        a.ai_open = True
        q = a.t('ai_q')[2]
        ans = {'zh': '第 37 行是「待人工确认」：孩子的 Fam.Al 是 No Age Limit（需要残障证明），工具按规则不改，请 RH 核对证明后手动处理。',
               'pt': 'A linha 37 está em "Verificação manual": o filho tem Fam.Al = No Age Limit (exige comprovante de deficiência); '
                     'a ferramenta não altera; o RH confere o comprovante e trata à mão.',
               'en': 'Row 37 is "manual check": the child has Fam.Al = No Age Limit (needs proof of disability); the tool does not change it; '
                     'HR checks the proof and handles it by hand.'}[lang]
        a.chat = [('me', q), ('ai', ans + '\n(demo: fake AI provider)')]
        a.build()
        a.refresh()
        grab(root, f'ui_{lang}_ai.png')
        a.ai_open = False
        a.settings()
        top = [w for w in root.winfo_children() if isinstance(w, tb.Toplevel)][-1]
        top.geometry('+60+60')
        top.attributes('-topmost', True)
        top.lift()
        top.update()
        grab(top, f'ui_{lang}_settings.png')
        top.destroy()
        for w in a.workers.values():
            w.state = 'done'
        a.parts, a.workers, a.last, a.queue = [], {}, None, None
        a.load(str(trx))
        a.build()
        a.tp.tree.selection_set('1')
        a.tp.show_info(**{**a.tp_cache[3], 'work': r'C:\Users\colega\Desktop\Transfer_Transferencias_lote'})  # 截图里不出现本机用户名
        a.tp.msg.configure(text=a.tp.t('m_run_ok').format(g=1, sk='', t='10:42:07'))
        grab(root, f'ui_{lang}_transfer.png')
        a.task = None
    root.destroy()


def page_shots():
    from tasks.afastamento import task as af
    from tasks.dependentes import task as dp
    from tasks.rescisao import task as rs
    from tests.jsh import ev, open_page, shot
    from tests import test_afastamento_page as T
    from tests import test_dependentes as D
    t = open_page('afastamento.html')      # 维护页打开、正在填写的瞬间
    try:
        t.send('Emulation.setDeviceMetricsOverride', width=1000, height=520, deviceScaleFactor=1, mobile=False)
        ev(t, f"localStorage.clear(); setup({json.dumps(T.ANA)})")
        ev(t, af.script([T.rec(2, T.ANA, '004', '2026-12-03', '2026-12-05', 3, 'A083')], 'start', 'zh', '_s'))
        ev(t, af.cmd('start', [2]))
        ev(t, "new Promise((r) => { const t0 = Date.now(); const f = () => document.querySelector('wa-dialog.pop') || Date.now() - t0 > 40000 ? r() : setTimeout(f, 100); f(); })", wait=True)
        shot(t, IMG / 'page_afastamento.png')
    finally:
        t.close()
    t = open_page('dependentes.html')
    try:
        t.send('Emulation.setDeviceMetricsOverride', width=1000, height=420, deviceScaleFactor=1, mobile=False)
        ev(t, 'localStorage.clear()')
        ev(t, dp.script(D.EVA, 'run', 'zh', '_s'))
        ev(t, f"flow({json.dumps(D.KID)}, {{full: true}})")
        ev(t, dp.cmd('run', [6]))
        ev(t, "new Promise((r) => { const t0 = Date.now(); const f = () => { const g = document.querySelector('wa-dialog.pop wa-tgrid[data-cols*=eSoc]');"
              " return g && /Up to 14/.test(g.shadowRoot.textContent) || Date.now() - t0 > 90000 ? r() : setTimeout(f, 100); }; f(); })", wait=True)
        shot(t, IMG / 'page_dependentes.png')
    finally:
        t.close()
    t = open_page('rescisao.html')
    try:
        t.send('Emulation.setDeviceMetricsOverride', width=900, height=520, deviceScaleFactor=1, mobile=False)
        ev(t, 'localStorage.clear()')
        tg = [{'row': i + 2, 'key': r, 'reg': r, 'filial': '0102', 'name': n} for i, (r, n) in enumerate([('100103', 'TESTE 1'), ('100109', 'TESTE 3'), ('100112', 'TESTE 4')])]
        ev(t, rs.script(tg, 'tick', 'zh', ''))
        ev(t, rs.cmd('tick', [2, 3, 4]), wait=True, timeout=120)
        shot(t, IMG / 'page_rescisao.png')
    finally:
        t.close()


EMOJI = set('✅❌⚠➖❓✔')


def text_runs(d, xy, s, f, fe):
    """普通字用雅黑，emoji 用 Windows 彩色 emoji 字体。"""
    x, y = xy
    for ch in s:
        font = fe if ch in EMOJI else f
        d.text((x, y + (1 if ch in EMOJI else 0)), ch, fill='#0F172A', font=font, embedded_color=ch in EMOJI)
        x += font.getlength(ch)


def draw_sheet(path, out, sheet=None, rows=16, pick=None):
    """结果 Excel 的前几行画成图（值 + 填充色）。pick = 要显示的列（表头开头），省略 = 全部列。"""
    import openpyxl
    from PIL import Image, ImageDraw, ImageFont
    wb = openpyxl.load_workbook(path)
    ws = wb[sheet] if isinstance(sheet, str) else wb.worksheets[sheet or 0]
    heads = [str(c.value or '') for c in ws[1]]
    cols = [i + 1 for i, h in enumerate(heads) if not pick or any(h.startswith(x) for x in pick)]
    f, fe = ImageFont.truetype(FONT, 13), ImageFont.truetype('C:/Windows/Fonts/seguiemj.ttf', 12)

    def cell(r, c):
        v = ws.cell(r, c).value
        return '' if v is None else str(v)[:34]
    W = [min(260, max(44, *(int(f.getlength(cell(r, c))) + 16 for r in range(1, rows + 1)))) for c in cols]
    img = Image.new('RGB', (sum(W) + 2, 26 * rows + 34), 'white')
    d = ImageDraw.Draw(img)
    d.text((6, 6), f'{Path(path).name} · {ws.title}', fill='#334155', font=f)
    for r in range(1, rows + 1):
        x, y = 1, 28 + 26 * (r - 1)
        for c, w in zip(cols, W):
            fl = ws.cell(r, c).fill
            rgb = fl.fgColor.rgb if fl is not None and fl.fill_type == 'solid' else None
            bg = '#' + rgb[-6:] if isinstance(rgb, str) and rgb != '00000000' else ('#EEF2FF' if r == 1 else 'white')
            d.rectangle((x, y, x + w, y + 26), fill=bg, outline='#CBD5E1')
            text_runs(d, (x + 6, y + 5), cell(r, c), f, fe)
            x += w
    img.save(out)


def excel_shots(tmp):
    from tasks.afastamento import task as af
    from tasks.dependentes import task as dp
    from tasks.rescisao import task as rs
    from tasks.transfer import core as tc
    from tests.transfer.fixtures import make_xlsx
    af.writeback(G / 'afastamento_in.xlsx', [(G / 'afastamento_res.json').read_text(encoding='utf-8')], 'start', 'zh', tmp / 'a.xlsx')
    draw_sheet(tmp / 'a.xlsx', IMG / 'excel_afastamento.png', 'Lançamentos', rows=9,
               pick=['Lote', 'Matrícula', 'Colaborador', 'Código', 'Data Afast', 'Resultado TOTVS', 'Detalhe TOTVS', 'Conferência'])
    dp.writeback(G / 'dependentes_in.xlsx', [(G / 'dependentes_res.json').read_text(encoding='utf-8')], 'run', 'zh', tmp / 'd.xlsx')
    draw_sheet(tmp / 'd.xlsx', IMG / 'excel_dependentes.png', rows=9, pick=['SRA', 'Filial', '结果', '类型', '原因', '处理说明'])
    import openpyxl
    wb = openpyxl.Workbook()
    wb.active.append(['Filial', 'Matricula', 'Nome'])
    regs = ['100103', '100106', '100109', '100112', '100115']
    for r in regs:
        wb.active.append(['0101', r, f'PESSOA {r}'])
    wb.save(tmp / 'r_in.xlsx')
    st = ['成功', '原本已勾', '跳过-分支不一致', '未找到', '成功']
    res = {i + 2: {'row': i + 2, 'reg': r, 'status': s, 'detail': '表格: 0102' if '分支' in s else '', 'ts': '2026-12-28 10:15'} for i, (r, s) in enumerate(zip(regs, st))}
    rs.writeback(tmp / 'r_in.xlsx', [json.dumps({'results': res})], 'tick', 'zh', tmp / 'r.xlsx')
    draw_sheet(tmp / 'r.xlsx', IMG / 'excel_rescisao.png', rows=6)
    src = make_xlsx(tmp / 't_in.xlsx', 25)
    people = tc.load_xlsx(src)
    v = ['✅已转岗', '✅已转岗', '❌在职', '⚠成本中心不符', '✅已转岗', '➖离职']
    state = {'people': people, 'groups_of': {p['reg']: 1 + i // 20 for i, p in enumerate(people)}, 'src': str(src),
             'status': {p['reg']: {'exec': '已提交 2026-12-28 10:20', 'verify': v[i % len(v)], 'evidence': '0102 br_verde'} for i, p in enumerate(people)}}
    tc.write_excel(state, tmp / 't.xlsx')
    draw_sheet(tmp / 't.xlsx', IMG / 'excel_transfer.png', 1, rows=10, pick=['Matricula', 'Nome', 'Filial PARA', '组号', '执行', '核查结果', '核查依据'])


def selftest_shot(exe=None):
    """exe（或源码）--selftest 的结果画成图。"""
    from PIL import Image, ImageDraw, ImageFont
    out = Path(tempfile.mkdtemp())
    cmd = [str(Path(exe).resolve())] if exe else [sys.executable, str(ROOT / 'app.pyw')]
    import openpyxl
    from tests.transfer.fixtures import make_xlsx
    wb = openpyxl.Workbook()
    wb.active.append(['Filial', 'Matricula', 'Nome'])
    wb.active.append(['0101', '100103', 'PESSOA TESTE'])
    wb.save(out / 'rescisao_in.xlsx')
    files = [str(p) for p in sorted(G.glob('*_in.xlsx'))] + [str(out / 'rescisao_in.xlsx'), str(make_xlsx(out / 'transfer_in.xlsx', 25))]
    t0 = time.time()
    r = subprocess.run(cmd + ['--selftest', str(out), *files], capture_output=True, text=True, encoding='utf-8', timeout=300)
    txt = (out / 'selftest.txt').read_text(encoding='utf-8') if (out / 'selftest.txt').exists() else r.stderr[-400:]
    import re
    lines = [f'> {Path(cmd[0]).name} --selftest  ({time.time() - t0:.1f} s, exit {r.returncode})', *re.split(r' (?=\w+=)', txt.strip()),
             *sorted(p.name for p in out.iterdir())]
    f = ImageFont.truetype(FONT, 15)
    img = Image.new('RGB', (900, 24 * len(lines) + 24), '#0F172A')
    d = ImageDraw.Draw(img)
    for i, s in enumerate(lines):
        d.text((14, 12 + 24 * i), s, fill='#4ADE80' if i == 1 and s == 'OK' else '#E2E8F0', font=f)
    img.save(IMG / 'selftest.png')
    return r.returncode == 0 and txt.startswith('OK')


def check():
    bad = [n for n in EXPECTED if not (IMG / n).exists() or (IMG / n).stat().st_size < (6_000 if 'settings' in n else 10_000)]
    print('missing / too small:', bad or 'none')
    return not bad


if __name__ == '__main__':
    IMG.mkdir(parents=True, exist_ok=True)
    if '--check' in sys.argv:
        sys.exit(0 if check() else 1)
    if '--exe' in sys.argv:
        sys.exit(0 if selftest_shot(sys.argv[sys.argv.index('--exe') + 1]) else 1)
    tmp = Path(tempfile.mkdtemp())
    th = threading.Thread(target=page_shots)     # 浏览器截图和界面截图同时做
    th.start()
    excel_shots(tmp)
    ui_shots(tmp)
    th.join()
    selftest_shot()
    sys.exit(0 if check() else 1)
