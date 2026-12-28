"""家属导入 · Dependentes · Dependants"""
ID = 'dependentes'
NAME = {'zh': '家属导入', 'pt': 'Dependentes', 'en': 'Dependants'}
PAGE = 'Dependants'
NEED = ['SRA / Nome do Colaborador', 'Filial', '(Data Admissão)']
PARALLEL = True


def match(sheets):
    h = next(iter(sheets.values()), [])
    return ('sra' in h or 'nome do colaborador' in h) and 'filial' in h
MODES = ['run', 'check']          # check = 正式脚本重跑一遍复核（结果另存，不覆盖）
STORE = 'dep_results'
# 浏览器结果 → 写回规则认的列（和旧 CSV 表头一致）
COLS = {'Etapa': 'stage', 'Resultado': 'status', 'Motivo': 'reason', 'Nota': 'nota', 'F11': 'f11n', 'Pagina': 'pageN',
        'Conferidos': 'checkedN', 'Alterados': 'modN', 'Pendentes': 'pendN', 'Nome no sistema': 'sysName', 'Registration': 'reg',
        'Branch': 'branch', 'C Center des': 'cdesc', 'Filial OK': 'filialOk', 'Detalhe': 'detail', 'Hora': 'ts'}
GOOD, MID = {'成功'}, {'待人工确认', '待确认'}


def _cell(v):
    if v is None:
        return ''
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    return str(v).strip()


def read(xlsx):
    """[{row, key, name, filial, admit}]：系统里姓名是大写无重音（Vitório → VITORIO）；Filial 补 4 位。"""
    import re
    import unicodedata
    import openpyxl
    wb = openpyxl.load_workbook(xlsx, read_only=True, data_only=True)
    rows = wb.worksheets[0].iter_rows(values_only=True)
    header = [_cell(v) for v in next(rows)]
    idx = {}
    for k, titles in {'name': ('SRA', 'Nome do Colaborador'), 'filial': ('Filial',)}.items():
        found = [t for t in titles if t in header]
        if not found:
            raise ValueError(f"表头里没有「{' / '.join(titles)}」列，实际表头: {header}")
        idx[k] = header.index(found[0])
    ia = header.index('Data Admissão') if 'Data Admissão' in header else None
    out = []
    for i, row in enumerate(rows, start=2):
        row = list(row) + [None] * len(header)
        name = ''.join(c for c in unicodedata.normalize('NFKD', _cell(row[idx['name']])) if not unicodedata.combining(c)).upper()
        if not name:
            continue
        filial = _cell(row[idx['filial']]).upper()
        if re.fullmatch(r'\d{1,3}', filial):
            filial = filial.zfill(4)
        admit = row[ia] if ia is not None else None
        out.append({'row': i, 'key': str(i), 'name': name, 'filial': filial,
                    'admit': admit.strftime('%Y-%m-%d') if hasattr(admit, 'strftime') else ''})
    wb.close()
    if not out:
        raise ValueError('SRA 列没有姓名')
    return out


def script(targets, mode, lang, ns):
    import json
    from pathlib import Path
    from tasks import bundle_js
    body = (Path(__file__).with_name('page.js')).read_text(encoding='utf-8')
    tg = json.dumps([{k: v for k, v in t.items() if k != 'key'} for t in targets], ensure_ascii=False, separators=(',', ':'))
    return bundle_js(body, lang, ns, **{'/*__TARGETS__*/[]': tg})


def cmd(mode, rows=None, limit=None):
    opt = "importar: true, tecla: 'F11', manutencao: true"
    opt += f', rows: {list(rows)}' if rows else ''
    opt += f', limit: {int(limit)}' if limit else ''
    return 'window.__a.start({%s});' % opt


def seed_js(text, ns=''):
    """工具里存的进度 → 注入前写回浏览器存储（只补浏览器里没有的行）。"""
    import json
    res = json.loads(text).get('results', {}) if text else {}
    return ("(() => { const d = %s, k = '%s%s'; let c = {}; try { c = JSON.parse(localStorage.getItem(k) || '{}'); } catch (e) {}"
            " for (const r in d) if (!(r in c)) c[r] = d[r]; localStorage.setItem(k, JSON.stringify(c)); })();") % (
        json.dumps(res, ensure_ascii=False), STORE, ns)


def parse(chunks):
    """一段或多段 __a.json() → {行号: 结果}；后面的覆盖前面的。"""
    import json
    out = {}
    for one in [chunks] if isinstance(chunks, str) else chunks:
        obj = json.loads(one.strip().strip("'"))
        if not isinstance(obj, dict) or 'results' not in obj:
            raise ValueError('not __a.json() output')
        out.update({int(k): v for k, v in obj['results'].items()})
    return out


def to_rows(res):
    """浏览器结果 → 写回规则的字典行（只要完成了的）。"""
    return [{'Linha': str(r), 'SRA': v.get('name', ''), 'Filial': v.get('filial', ''),
             **{c: '' if v.get(k) is None else str(v.get(k)) for c, k in COLS.items()}} for r, v in sorted(res.items()) if v.get('fin')]


def writeback(xlsx, chunks, mode, lang, out):
    """chunks = 各窗口的 __a.json()。原文件不动，写到 out。返回 {结果: 人数}。"""
    res = parse(chunks)
    from engine import xl
    from tasks.dependentes import writeback as wbk
    final = xl.save_copy(xlsx, out, lambda wb: wbk.apply(wb, [('app', '', to_rows(res))]))
    counts = {}
    for r, _, _ in final.values():
        counts[r] = counts.get(r, 0) + 1
    return counts


def tier(status):
    return 'ok' if status in GOOD else 'mid' if status in MID else 'bad'
