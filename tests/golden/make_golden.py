"""用【旧工具】的代码把假数据写回一遍，存成标准答案（只在旧仓库在本机时运行一次）。
python tests/golden/make_golden.py dependentes|afastamento|transfer"""
import importlib
import json
import shutil
import sys
from pathlib import Path

import openpyxl

HERE = Path(__file__).parent
OLD = Path(__file__).resolve().parents[3]          # C:\Users\<you>
P = lambda name, xlsx: (HERE / f'{name}_{xlsx}')   # noqa: E731


def old(repo, *mods):
    sys.path.insert(0, str(OLD / repo))
    return [importlib.import_module(m) for m in mods]


def dependentes():
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(['SRA', 'Filial', 'Data Admissão', 'Matrícula'])
    people = [('ANA TESTE UM', '0101'), ('BRUNO TESTE DOIS', '0102'), ('CARLA TESTE TRES', '0103'),
              ('DIEGO TESTE QUATRO', '0104'), ('EVA TESTE CINCO', '0105'), ('FABIO TESTE SEIS', '0106'), ('GABI TESTE SETE', '0107')]
    for n, f in people:
        ws.append([n, f, None, '9' + f])
    wb.save(P('dependentes', 'in.xlsx'))
    base = lambda r, **k: {'row': r, 'name': people[r - 2][0], 'filial': people[r - 2][1], 'admit': '', 'stage': '维护', 'reason': '', 'nota': '',  # noqa
                           'sysName': people[r - 2][0], 'reg': '99' + str(r).zfill(4), 'branch': people[r - 2][1], 'cdesc': 'CC TESTE',
                           'filialOk': '是', 'detail': '', 'ts': '2026-12-28 10:00:00', 'fin': True, 'f11n': 2, 'pageN': 2,
                           'checkedN': 2, 'modN': 2, 'pendN': 0, **k}
    res = {2: base(2, status='成功', nota='eSoc 空→01；Fam.Al 空→1'),
           3: base(3, status='成功', nota='F11 提示家属已存在（重复录入），本次只更新维护；eSoc 02→03', modN=1),
           4: base(4, status='成功', nota='F11 提示家属已存在（重复录入），本次只更新维护；值已正确，无需修改', modN=0),
           5: base(5, status='待人工确认', reason='调岗员工：系统网点 0199', filialOk='否'),
           6: base(6, status='待人工确认', reason='No Age Limit（残障家属）；Kinship 为空', pendN=2),
           7: base(7, status='失败', stage='导入', reason='无可导入家属', f11n=0),
           8: base(8, status='待确认', stage='维护', reason='Branch 窗口没出现（已跳过，重试一次）')}
    (HERE / 'dependentes_res.json').write_text(json.dumps({'results': res}, ensure_ascii=False, indent=1), encoding='utf-8')
    core, = old('protheus-dependentes', 'core')
    core.writeback_copy(P('dependentes', 'in.xlsx'), json.dumps({'results': res}, ensure_ascii=False), P('dependentes', 'out.xlsx'))


if __name__ == '__main__':
    globals()[sys.argv[1]]()
    print('golden written for', sys.argv[1])
