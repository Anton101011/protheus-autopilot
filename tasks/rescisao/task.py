"""离职勾选 · Rescisões em lote · Termination in Batches"""
ID = 'rescisao'
NAME = {'zh': '离职勾选', 'pt': 'Rescisões em lote', 'en': 'Termination in Batches'}
PAGE = 'Supplemental Termination in Batches'
NEED = ['A: Filial', 'B: Matricula', 'C: Nome']
PARALLEL = False


def match(sheets):
    h = next(iter(sheets.values()), [])
    return len(h) >= 3 and h[0].startswith('filial') and h[1].startswith('matric') and h[2].startswith('nome') and 'cpf' not in h
MODES = ['tick', 'dry']           # dry = 试运行：只找人核对，不点
STORE = 'resc_results'
# 结果 → (图标, 葡语, 填充色)
ST = {'成功': ('✅', 'Marcado', 'C6EFCE'), '原本已勾': ('✅', 'Já marcado', 'C6EFCE'), '试运行-找到': ('➖', 'Simulação - encontrado', 'D9D9D9'),
      '跳过-分支不一致': ('❌', 'Pulado - filial diferente', 'FFC7CE'), '跳过-姓名不一致': ('❌', 'Pulado - nome diferente', 'FFC7CE'),
      '未找到': ('❌', 'Não encontrado', 'FFC7CE'), '失败': ('❌', 'Falha', 'FFC7CE')}
DET_PT = [('表格中没有这个工号', 'Matrícula não está na tabela'), ('翻到表格末尾也没看到', 'Não encontrado até o fim da tabela'),
          ('在翻页间隙', 'No intervalo entre páginas'), ('读不到勾选状态', 'Não foi possível ler a marcação'), ('无法选中该行', 'Não conseguiu selecionar a linha'),
          ('选中后行不在屏幕上', 'Linha sumiu após selecionar'), ('选中时已勾上', 'Marcado ao selecionar'), ('双击后状态', 'Estado após duplo clique'),
          ('表格', 'Tabela'), ('行不在屏幕上', 'linha fora da tela')]
HEAD = ['结果 · Resultado', '说明 · Detalhe', '时间 · Hora']


def _cell(v):
    if v is None:
        return ''
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    return str(v).strip()


def read(xlsx):
    """A 列 Filial、B 列 Matricula、C 列 Nome（第一行表头）。工号补 6 位；不是数字或重复时报错。"""
    import re
    import openpyxl
    wb = openpyxl.load_workbook(xlsx, read_only=True, data_only=True)
    out, bad = [], []
    for i, row in enumerate(wb.worksheets[0].iter_rows(min_row=2, values_only=True), start=2):
        filial, reg, name = (_cell(v) for v in (list(row) + [None] * 3)[:3])
        if not reg:
            continue
        if not re.fullmatch(r'\d{1,6}', reg):
            bad.append((i, reg))
            continue
        out.append({'row': i, 'key': reg.zfill(6), 'reg': reg.zfill(6), 'filial': filial, 'name': name})
    wb.close()
    regs = [t['reg'] for t in out]
    if bad or len(set(regs)) != len(regs) or not out:
        raise ValueError(f'工号不对 / Matrícula inválida: {bad}' if bad else
                         f'重复工号 / Matrícula duplicada: {sorted({r for r in regs if regs.count(r) > 1})}' if out else 'B 列没有工号')
    return sorted(out, key=lambda t: t['reg'])


def script(targets, mode, lang, ns):
    import json
    from pathlib import Path
    from tasks import bundle_js
    tg = json.dumps([{k: t[k] for k in ('row', 'reg', 'filial', 'name')} for t in targets], ensure_ascii=False, separators=(',', ':'))
    return bundle_js(Path(__file__).with_name('page.js').read_text(encoding='utf-8'), lang, ns, **{'/*__TARGETS__*/[]': tg})


def cmd(mode, rows=None, limit=None):
    opt = ['dry: true'] if mode == 'dry' else []
    opt += [f'rows: {list(rows)}'] if rows else []
    opt += [f'limit: {int(limit)}'] if limit else []
    return 'window.__a.start({%s});' % ', '.join(opt)


def seed_js(text, ns=''):
    import json
    res = json.loads(text).get('results', {}) if text else {}
    return ("(() => { const d = %s, k = '%s%s'; let c = {}; try { c = JSON.parse(localStorage.getItem(k) || '{}'); } catch (e) {}"
            " for (const r in d) if (!(r in c)) c[r] = d[r]; localStorage.setItem(k, JSON.stringify(c)); })();") % (
        json.dumps(res, ensure_ascii=False), STORE, ns)


def parse(chunks):
    import json
    out = {}
    for one in [chunks] if isinstance(chunks, str) else chunks:
        out.update({int(k): v for k, v in json.loads(one)['results'].items()})
    return out


def det_pt(s):
    for a, b in DET_PT:
        s = s.replace(a, b)
    return s


def writeback(xlsx, chunks, mode, lang, out):
    """第一张表末尾 3 列结果（中葡双语、上色）+「总结 · Resumo」。返回 {结果: 人数}。"""
    from engine import xl
    res, counts = parse(chunks), {}

    def fn(wb):
        ws = wb.worksheets[0]
        head = [c.value for c in ws[1]]
        col = head.index(HEAD[0]) + 1 if HEAD[0] in head else ws.max_column + 1
        xl.head(ws, 1, HEAD, col)
        for r, v in sorted(res.items()):
            icon, pt, color = ST.get(v['status'], ('❓', v['status'], 'FFEB9C'))
            det = v.get('detail') or ''
            ws.cell(r, col, f"{icon} {v['status']} · {pt}").fill = xl.fill(color)
            ws.cell(r, col + 1, f'{det} / {det_pt(det)}' if det else None)
            ws.cell(r, col + 2, v.get('ts'))
            counts[v['status']] = counts.get(v['status'], 0) + 1
        if '总结 · Resumo' in wb.sheetnames:
            del wb['总结 · Resumo']
        sm = wb.create_sheet('总结 · Resumo', 1)
        xl.head(sm, 1, ['结果 · Resultado', '人数 · Qtde'])
        for s, n in counts.items():
            sm.append([f'{ST.get(s, ("❓", s))[0]} {s} · {ST.get(s, ("", s))[1]}', n])
        sm.append(['合计 · Total', sum(counts.values())])
        sm.column_dimensions['A'].width = 44
    xl.save_copy(xlsx, out, fn)
    return counts
TIER = {'ok': {'成功', '原本已勾', '试运行-找到'}, 'mid': set()}
