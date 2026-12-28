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
