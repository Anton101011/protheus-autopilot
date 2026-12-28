"""家属导入插件：写回和旧工具逐格一致、读表、命令、页面脚本（续跑 / 多窗口 / 只点安全按钮 / 敏感数据不改）。"""
import json
from pathlib import Path

import pytest

from tasks.dependentes import task
from tests.jsh import ev, open_page
from tests.xlcmp import same

G = Path(__file__).parent / 'golden'
T = [{'row': 2, 'key': '2', 'name': 'ANA TESTE', 'filial': '0101', 'admit': '2026-12-01'},
     {'row': 3, 'key': '3', 'name': 'JOAO TESTE', 'filial': '0102', 'admit': ''}]


def test_golden(tmp_path):
    out = tmp_path / 'out.xlsx'
    counts = task.writeback(G / 'dependentes_in.xlsx', [(G / 'dependentes_res.json').read_text(encoding='utf-8')], 'run', 'zh', out)
    assert same(out, G / 'dependentes_out.xlsx') == []
    assert counts == {'成功': 2, '无需处理': 1, '待人工确认': 2, '失败': 1, '中断': 1}


def test_seed_then_resume(tmp_path):
    js = task.seed_js('{"results": {"2": {"row": 2, "status": "成功", "fin": true}}}', '_w9')
    assert "'dep_results_w9'" in js and '"fin": true' in js


def test_read():
    t = task.read(G / 'dependentes_in.xlsx')
    assert len(t) == 7 and t[0] == {'row': 2, 'key': '2', 'name': 'ANA TESTE UM', 'filial': '0101', 'admit': ''}


def test_cmd():
    assert task.cmd('run', [2, 3]) == "window.__a.start({importar: true, tecla: 'F11', manutencao: true, rows: [2, 3]});"
    assert 'limit: 3' in task.cmd('check', limit=3)


@pytest.fixture(scope='module')
def tab():
    t = open_page('dependentes.html')
    yield t
    t.close()


def test_resume_and_ns(tab):
    ev(tab, 'localStorage.clear()')
    ev(tab, task.seed_js('{"results": {"2": {"row": 2, "status": "成功", "fin": true}}}', '_w1'))
    ev(tab, task.script(T, 'run', 'zh', '_w1'))
    p = ev(tab, 'window.__a.progress()')
    assert (p['n'], p['done'], p['fin'], p['counts'], p['running']) == (2, 1, [2], {'成功': 1}, False)
    ev(tab, task.script(T, 'run', 'zh', '_w2'))
    assert ev(tab, 'window.__a.progress().done') == 0          # _w2 看不到 _w1 的进度


@pytest.mark.parametrize('scene, clicks', [('branch', ['Cancel']), ('maint', ['Close', 'Exit page'])])
def test_recover_only_safe_buttons(tab, scene, clicks):
    ev(tab, task.script(T, 'run', 'zh', '_fx'))
    assert ev(tab, 'window.__a.ready()') is True
    ev(tab, f"clicks.length = 0; scene('{scene}')")
    assert ev(tab, 'window.__a._recover()', wait=True) is True
    assert ev(tab, 'clicks') == clicks
    assert ev(tab, "document.querySelectorAll('wa-dialog.pop').length") == 0


def test_recover_at_list_clicks_nothing(tab):
    ev(tab, "clicks.length = 0; scene('none')")
    assert ev(tab, 'window.__a._recover()', wait=True) is True and ev(tab, 'clicks') == []


@pytest.mark.parametrize('dep, why', [
    (['01', 'FILHO TESTE', 'F - Child', '01/01/2000', 'No', '03', '', 'No Age Limit'], 'No Age Limit'),
    (['01', 'CONJUGE TESTE', '', '01/01/1990', '', '01', '', ''], 'Kinship 为空'),
])
def test_sensitive_untouched(tab, dep, why):
    """敏感情况：不编辑任何单元格、不点 Confirm，记待人工确认，回到主列表。"""
    ev(tab, 'localStorage.clear()')
    ev(tab, task.script([{'row': 6, 'key': '6', 'name': 'EVA TESTE CINCO', 'filial': '0105', 'admit': ''}], 'run', 'zh', '_s'))
    ev(tab, f"clicks.length = 0; flow({json.dumps(dep)})")
    ev(tab, "window.__a.results.set(6, {row: 6, name: 'EVA TESTE CINCO', filial: '0105', stage: '导入', status: '成功', "
            "reason: '', reg: '990006', branch: '0105', f11n: 1})")
    assert ev(tab, 'window.__a._maint(window.__a._target(6))', wait=True, timeout=120) is True
    r = ev(tab, 'window.__a.results.get(6)')
    assert r['status'] == '待人工确认' and why in r['reason']
    assert 'Confirm' not in ev(tab, 'clicks') and ev(tab, 'window.edits') == 0
    assert ev(tab, "document.querySelectorAll('wa-dialog.pop').length") == 0


KID = ['01', 'FILHO TESTE', 'F - Child', '01/01/2020', 'No', '', '', 'Not Dependent']
EVA = [{'row': 6, 'key': '6', 'name': 'EVA TESTE CINCO', 'filial': '0105', 'admit': ''}]


def full_run(tab, locks=0):
    ev(tab, 'localStorage.clear()')
    ev(tab, task.script(EVA, 'run', 'zh', '_f'))
    ev(tab, f"clicks.length = 0; flow({json.dumps(KID)}, {{full: true, locks: {locks}}})")
    ev(tab, task.cmd('run', [6]), wait=True, timeout=300)
    return ev(tab, 'window.__a.results.get(6)')


def test_full_run_to_confirm(tab):
    """正常走完：搜索 → F11 导入 → Branch → 改 eSoc 03、Fam.Al Up to 14（6 岁的孩子）→ Confirm → Success。"""
    r = full_run(tab)
    assert r['status'] == '成功' and 'eSoc 空→03' in r['nota'] and 'Up to 14' in r['nota'], r
    assert ev(tab, 'window.saved') == 1 and ev(tab, "clicks.filter((c) => c === 'Confirm').length") == 1
    assert ev(tab, "document.querySelectorAll('wa-dialog.pop').length") == 0


def test_locked_by_other_user_retried(tab):
    """Confirm 提示记录被别人占用 → 只点 Close 关掉现场 → 跳过 → 最后重试成功（F11 这次提示已存在）。"""
    r = full_run(tab, locks=1)
    assert r['status'] == '成功' and '已存在' in r['nota'], r
    c = ev(tab, 'clicks')
    assert c.count('Confirm') == 2 and ev(tab, 'window.saved') == 1 and 'Save' not in c
