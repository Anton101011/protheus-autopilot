"""批量调动 · Transferências · Transfers"""
ID = 'transfer'
NAME = {'zh': '批量调动', 'pt': 'Transferências', 'en': 'Transfers'}
PAGE = 'Transfers'
NEED = ['Matricula', 'CPF', 'Nome…', 'Filial PARA', 'Centro de custo PARA']
PARALLEL = False


def match(sheets):
    h = next(iter(sheets.values()), [])
    return all(k in h for k in ('matricula', 'cpf', 'filial para', 'centro de custo para'))
MODES = ['groups']                # 保持 v2 原有模式：分组列表 + 复制脚本 / 注入到浏览器（ui/transfer_page.py）


def read(xlsx):
    from tasks.transfer import core
    return [dict(p, key=p['reg']) for p in core.load_xlsx(xlsx)]
