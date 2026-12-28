"""请假录入页面脚本在假 Leave File 上跑（设计 §9.1）：正常走完 / 已存在 / 日期重叠 / 关账期 / 新员工空白行 / ICD；
记录被占用 → 只点安全按钮 → 最后重试成功；不认识的弹窗 → 不保存跳过；复核只读；续跑不重做。"""
import json

import pytest

from tasks.afastamento import task
from tests.jsh import ev, open_page

ANA = [{'reg': '100201', 'branch': '0101', 'name': 'ANA TESTE UM', 'legend': 'br_verde',
        'recs': [{'seq': '001', 'aus': '001', 'dt': '10/01/2026', 'dias': 2, 'fim': '10/02/2026'}]},
       {'reg': '100201', 'branch': '0199', 'name': 'ANA TESTE UM', 'legend': 'br_pink', 'recs': []}]
BIA = [{'reg': '100202', 'branch': '0101', 'name': 'BIA TESTE DOIS', 'recs': [{'seq': '001', 'aus': '004', 'dt': '12/10/2026', 'dias': 1, 'fim': '12/10/2026'}]}]
CAIO = [{'reg': '100203', 'branch': '0102', 'name': 'CAIO TESTE TRES', 'recs': []}]


def rec(r, p, aus, ini, fim, dias, cid=''):
    return {'r': r, 'lote': 1, 'reg': p[0]['reg'], 'nome': p[0]['name'], 'aus': aus, 'ini': ini, 'fim': fim, 'dias': dias, 'cid': cid}


@pytest.fixture
def tab():
    t = open_page('afastamento.html')
    ev(t, 'localStorage.clear()')
    yield t
    t.close()


def run(tab, people, data, mode='start', locks=0):
    ev(tab, f"setup({json.dumps(people)}, {{locks: {locks}}}); clicks.length = 0")
    ev(tab, task.script(data, mode, 'zh', '_t'))
    ev(tab, task.cmd(mode, [d['r'] for d in data]), wait=True, timeout=400)
    j = json.loads(ev(tab, 'window.__a.json()'))
    return {int(k): v for k, v in j['results' if mode == 'start' else 'check'].items()}


def test_normal_exists_overlap_closed_fresh(tab):
    data = [rec(2, ANA, '004', '2026-12-03', '2026-12-05', 3, 'A083'), rec(3, BIA, '004', '2026-12-10', '2026-12-10', 1),
            rec(4, BIA, '001', '2026-12-10', '2026-12-11', 2), rec(5, CAIO, '001', '2026-11-28', '2026-11-29', 2)]
    res = run(tab, ANA + BIA + CAIO, data)
    assert {k: v['status'] for k, v in res.items()} == {2: 'ok', 3: 'exists', 4: 'overlap', 5: 'ok'}
    assert 'CID A08.3' in res[2]['det'] and ev(tab, 'window.saved') == 2
    assert ev(tab, "clicks.filter((c) => c === 'Yes').length") == 1                 # 关账期提示点 Yes
    assert not {'Save', 'No', 'Continue editing'} & set(ev(tab, 'clicks'))
    assert ev(tab, "PEOPLE.find((p) => p.reg === '100203').recs.map((r) => r.aus + ' ' + r.dt + ' ' + r.fim).join()") == '001 11/28/2026 11/29/2026'


def test_locked_then_retried(tab):
    """第一次 Confirm 提示记录被别人占用 → 关提示、不保存退出（Exit page）→ 本批最后重试 → 成功，只保存一次。"""
    res = run(tab, ANA, [rec(2, ANA, '004', '2026-12-03', '2026-12-05', 3)], locks=1)
    assert res[2]['status'] == 'ok' and ev(tab, 'window.saved') == 1
    c = ev(tab, 'clicks')
    assert c.count('Confirm') == 2 and 'Exit page' in c and 'Save' not in c


def test_unknown_popup_skipped_without_saving(tab):
    res = run(tab, ANA, [rec(2, ANA, '999', '2026-12-03', '2026-12-05', 3)])
    assert res[2]['status'] == 'fail' and '999' in res[2]['det'] and ev(tab, 'window.saved') is None
    c = ev(tab, 'clicks')
    assert 'Confirm' not in c and 'Save' not in c and 'Exit page' in c
    assert ev(tab, "document.querySelectorAll('wa-dialog.pop, wa-dialog.maint').length") == 0     # 回到主页面


def test_check_is_read_only(tab):
    res = run(tab, BIA + CAIO, [rec(3, BIA, '004', '2026-12-10', '2026-12-10', 1), rec(5, CAIO, '001', '2026-12-01', '2026-12-01', 1)], mode='check')
    assert {k: v['st'] for k, v in res.items()} == {3: 'ok', 5: 'missing'}
    assert ev(tab, 'window.edits') == 0 and 'Confirm' not in ev(tab, 'clicks')


def test_resume_does_not_redo(tab):
    data = [rec(2, ANA, '004', '2026-12-03', '2026-12-05', 3)]
    assert run(tab, ANA, data)[2]['status'] == 'ok'
    ev(tab, 'location.reload()')
    ev(tab, "new Promise((r) => setTimeout(r, 800))", wait=True)
    assert run(tab, ANA, data)[2]['status'] == 'ok'                                   # 刷新后结果还在，没再进维护页
    assert 'Maintenance' not in ev(tab, 'clicks')
