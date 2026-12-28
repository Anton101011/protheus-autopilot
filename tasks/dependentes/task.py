"""家属导入 · Dependentes · Dependants"""
ID = 'dependentes'
NAME = {'zh': '家属导入', 'pt': 'Dependentes', 'en': 'Dependants'}
PAGE = 'Dependants'
NEED = ['SRA / Nome do Colaborador', 'Filial', '(Data Admissão)']
PARALLEL = True


def match(sheets):
    h = next(iter(sheets.values()), [])
    return ('sra' in h or 'nome do colaborador' in h) and 'filial' in h
