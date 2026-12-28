"""离职勾选：按工号翻页找人、核对后勾选；不一致不勾；原本已勾的不动；试运行不点；从不取消、从不点 Calculate；结果写回 Excel。"""
import json

import openpyxl
import pytest

from tasks.rescisao import task
from tests.jsh import ev, open_page

# 页面里第 i 个人：工号 100100+3i，Branch 0101/0102 交替，姓名 TESTE i；第 5、20 个原本已勾
P = lambda i, **k: {'filial': '0101' if i % 2 == 0 else '0102', 'reg': str(100100 + i * 3), 'name': f'TESTE {i}', **k}  # noqa: E731


def xlsx(tmp_path, people):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(['Filial', 'Matricula', 'Nome'])
    for p in people:
        ws.append([p['filial'], p['reg'], p['name']])
    f = tmp_path / 'resc.xlsx'
    wb.save(f)
    return f


@pytest.fixture
def tab():
    t = open_page('rescisao.html')
    ev(t, 'localStorage.clear()')
    yield t
    t.close()


def run(tab, tmp_path, people, mode='tick'):
    targets = task.read(xlsx(tmp_path, people))
    ev(tab, task.script(targets, mode, 'zh', ''))
    assert ev(tab, 'window.__a.ready()') is True
    ev(tab, task.cmd(mode, [t['row'] for t in targets]), wait=True, timeout=120)
    return {r['reg']: r for r in json.loads(ev(tab, 'window.__a.json()'))['results'].values()}, targets


def test_tick_found_across_pages(tab, tmp_path):
    res, _ = run(tab, tmp_path, [P(1), P(12), P(27)])
    assert {k: v['status'] for k, v in res.items()} == {'100103': '成功', '100136': '成功', '100181': '成功'}
    assert set(ev(tab, 'state()')) == {'100103', '100136', '100181', '100115', '100160'}


def test_mismatch_not_ticked(tab, tmp_path):
    res, _ = run(tab, tmp_path, [P(2, name='OUTRA PESSOA'), P(3, filial='0909'), P(4, reg='100104')])
    assert [res[r]['status'] for r in ('100106', '100109', '100104')] == ['跳过-姓名不一致', '跳过-分支不一致', '未找到']
    assert ev(tab, 'window.toggles || 0') == 0


def test_already_ticked_kept_and_never_untick(tab, tmp_path):
    res, _ = run(tab, tmp_path, [P(5), P(6)])
    assert res['100115']['status'] == '原本已勾' and res['100118']['status'] == '成功'
    assert '100160' in ev(tab, 'state()')                      # 不在名单里的已勾行仍是勾着的
    assert ev(tab, 'window.toggles') == 1


def test_dry_no_clicks(tab, tmp_path):
    res, _ = run(tab, tmp_path, [P(7), P(8)], mode='dry')
    assert {v['status'] for v in res.values()} == {'试运行-找到'} and (ev(tab, 'window.toggles || 0')) == 0


def test_no_calculate_and_progress(tab, tmp_path):
    res, targets = run(tab, tmp_path, [P(9), P(10)])
    assert 'Calculate' not in ev(tab, 'clicks')
    p = ev(tab, 'window.__a.progress()')
    assert (p['n'], p['done'], sorted(p['fin']), p['running']) == (2, 2, [2, 3], False)


def test_writeback_all_rows(tmp_path):
    people = [P(1), P(2, name='X'), P(5), P(7)]
    src = xlsx(tmp_path, people)
    t = task.read(src)
    res = {'2': dict(t[0], status='成功', detail=''), '3': dict(t[1], status='跳过-姓名不一致', detail='表格: TESTE 2'),
           '4': dict(t[2], status='原本已勾', detail=''), '5': dict(t[3], status='试运行-找到', detail='')}
    out = tmp_path / 'out.xlsx'
    counts = task.writeback(src, [json.dumps({'results': res}, ensure_ascii=False)], 'tick', 'zh', out)
    ws = openpyxl.load_workbook(out).worksheets[0]
    assert ws.cell(1, 4).value == '结果 · Resultado'
    got = [(ws.cell(r, 4).value, ws.cell(r, 4).fill.fgColor.rgb[-6:]) for r in range(2, 6)]
    assert got == [('✅ 成功 · Marcado', 'C6EFCE'), ('❌ 跳过-姓名不一致 · Pulado - nome diferente', 'FFC7CE'),
                   ('✅ 原本已勾 · Já marcado', 'C6EFCE'), ('➖ 试运行-找到 · Simulação - encontrado', 'D9D9D9')]
    assert 'Tabela' in ws.cell(3, 5).value and counts == {'成功': 1, '跳过-姓名不一致': 1, '原本已勾': 1, '试运行-找到': 1}
    assert '总结 · Resumo' in openpyxl.load_workbook(out).sheetnames
