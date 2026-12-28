"""离职勾选 · Rescisões em lote · Termination in Batches"""
ID = 'rescisao'
NAME = {'zh': '离职勾选', 'pt': 'Rescisões em lote', 'en': 'Termination in Batches'}
PAGE = 'Supplemental Termination in Batches'
NEED = ['A: Filial', 'B: Matricula', 'C: Nome']
PARALLEL = False


def match(sheets):
    h = next(iter(sheets.values()), [])
    return len(h) >= 3 and h[0].startswith('filial') and h[1].startswith('matric') and h[2].startswith('nome') and 'cpf' not in h
