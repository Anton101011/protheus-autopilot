"""批量调动 · Transferências · Transfers"""
ID = 'transfer'
NAME = {'zh': '批量调动', 'pt': 'Transferências', 'en': 'Transfers'}
PAGE = 'Transfers'
NEED = ['Matricula', 'CPF', 'Nome…', 'Filial PARA', 'Centro de custo PARA']
PARALLEL = False


def match(sheets):
    h = next(iter(sheets.values()), [])
    return all(k in h for k in ('matricula', 'cpf', 'filial para', 'centro de custo para'))
