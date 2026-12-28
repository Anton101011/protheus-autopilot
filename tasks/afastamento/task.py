"""请假录入 · Afastamentos · Leave File"""
ID = 'afastamento'
NAME = {'zh': '请假录入', 'pt': 'Afastamentos', 'en': 'Leave File'}
PAGE = 'Leave File'
SHEET = 'Lançamentos'
COLS = ['Lote', 'Matrícula', 'Colaborador', 'Código Ausência', 'Data Afastamento', 'Dias', 'Data Fim', 'CID', 'Status']
NEED = [f'{SHEET}: ' + ', '.join(COLS)]
PARALLEL = True


def match(sheets):
    from tasks import _norm
    h = sheets.get(SHEET)
    return h is not None and all(_norm(c) in h for c in COLS)
MODES = ['start', 'check']        # check = 只看不改，逐条打开核对
STORE = 'afast_results'


def read(xlsx):
    from tasks.afastamento import core
    return [dict(d, row=d['r'], key=d['reg']) for d in core.read_xlsx(xlsx)]


def script(targets, mode, lang, ns):
    import json
    from pathlib import Path
    from tasks import bundle_js
    data = [{k: v for k, v in t.items() if k not in ('row', 'key')} for t in targets]
    body = Path(__file__).with_name('page.js').read_text(encoding='utf-8')
    return bundle_js(body, lang, ns, **{'/*__DATA__*/[]': json.dumps(data, ensure_ascii=False, separators=(',', ':')), '/*__AUTORUN__*/': ''})


def cmd(mode, rows=None, limit=None):
    """mode = start | check；check 核对全部（all），不只是这个浏览器录过的。"""
    import json
    opt = {k: v for k, v in (('rows', list(rows) if rows else None), ('limit', limit), ('all', mode == 'check')) if v}
    return f'window.__a.{mode}({json.dumps(opt)});'


def seed_js(text, ns=''):
    from tasks.afastamento import core
    return core.seed_js(text, ns)


def parse(chunks):
    from tasks.afastamento import core
    return core.parse_results(chunks)


def writeback(xlsx, chunks, mode, lang, out):
    from tasks.afastamento import core
    return core.writeback(xlsx, chunks, lang, out)[1]
TIER = {'ok': {'ok', 'exists'}, 'mid': {'overlap', 'diff', 'notfound'}}   # 其余 = ❌
