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


def afastamento():
    from datetime import datetime
    wb = openpyxl.Workbook()
    wb.active.title = 'Resumo'
    ws = wb.create_sheet('Lançamentos')
    ws.append(['Lote', 'Matrícula', 'Colaborador', 'Código Ausência', 'Data Afastamento', 'Dias', 'Data Fim', 'CID', 'Status'])
    rows = [(1, '000101', 'FULANO A', '004', datetime(2026, 11, 28), 4, datetime(2026, 12, 1), 'R51', 'PRONTO'),
            (1, '000101', 'FULANO A', '004', datetime(2026, 12, 5), 2, datetime(2026, 12, 6), '', 'PRONTO'),
            (1, '000102', 'FULANO B', '004', datetime(2026, 11, 20), 5, datetime(2026, 11, 24), '', 'PRONTO'),
            (2, '000103', 'FULANO C', '004', datetime(2026, 11, 2), 1, datetime(2026, 11, 2), 'B301', 'PRONTO'),
            (2, '000104', 'FULANO D', '004', datetime(2026, 11, 3), 2, datetime(2026, 11, 4), 'B301', 'PRONTO'),
            (2, '000105', 'FULANO E', '004', datetime(2026, 11, 6), 3, datetime(2026, 11, 8), '', 'PRONTO'),
            (3, '000106', 'FULANO F', '004', datetime(2026, 11, 9), 1, datetime(2026, 11, 9), '', 'PRONTO'),
            (3, '000107', 'FULANO G', '004', datetime(2026, 11, 10), 1, datetime(2026, 11, 10), '', 'ERRO')]
    for r in rows:
        ws.append(list(r))
    wb.save(P('afastamento', 'in.xlsx'))
    t = '28/12/2026, 10:00:00'
    res = {'2': {'r': 2, 'status': 'ok', 'det': 'Seq 001, 11/28/2026, 4 天 → 12/01/2026', 't': t},
           '3': {'r': 3, 'status': 'exists', 'det': '系统已有 004 12/05/2026（Sequence 002），没新增', 't': t},
           '4': {'r': 4, 'status': 'overlap', 'det': '和已有记录 Seq 001（004 11/19/2026~11/21/2026）日期重叠，没新增', 't': t},
           '5': {'r': 5, 'status': 'fail', 'det': 'CID B301 直接输入也没成功（没保存）', 't': t},
           '6': {'r': 6, 'status': 'ok', 'det': 'Seq 003', 't': t}, '7': {'r': 7, 'status': 'ok', 'det': 'Seq 004', 't': t}}
    chk = {'6': {'st': 'diff', 'det': '天数 3≠2', 't': '28/12/2026, 11:00:00'},
           '7': {'st': 'missing', 'det': '系统里没有 004 11/06/2026（共 3 条记录）', 't': '28/12/2026, 11:00:00'},
           '8': {'st': 'ok', 'det': 'ok', 't': '28/12/2026, 11:00:00'}}
    text = json.dumps({'tool': 'protheus-afastamento', 'v': 7, 'ns': '', 'results': res, 'check': chk}, ensure_ascii=False)
    (HERE / 'afastamento_res.json').write_text(text, encoding='utf-8')
    for lang in ('zh', 'pt'):
        shutil.copyfile(P('afastamento', 'in.xlsx'), HERE / f'afastamento_tmp.xlsx')
        core, = old('protheus-afastamento', 'afast_core')
        core.writeback(P('afastamento', 'in.xlsx'), [text], lang, P('afastamento', f'out_{lang}.xlsx'))
    (HERE / 'afastamento_tmp.xlsx').unlink()


if __name__ == '__main__':
    globals()[sys.argv[1]]()
    print('golden written for', sys.argv[1])
