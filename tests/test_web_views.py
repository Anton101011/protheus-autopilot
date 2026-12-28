"""看板 / 历史 / 提示词三页（无界面 Chrome + 假 api）：4 张图、筛选重新取数、导出参数、快照→历史→打开、提示词版本切换。"""
import json
import time

from tests.test_web_ui import tab, ui  # noqa: F401  (pytest fixtures)


def calls(ui, name):
    return json.loads(ui.js(f'JSON.stringify(CALLS.filter(c => c[0] === {json.dumps(name)}))'))


def test_dashboard_four_charts_and_kpis(ui):
    ui.open('empty', view='dashboard')
    ui.wait('document.querySelectorAll(".chart canvas").length === 4')
    m = ui.text('main')
    assert '1,284' in m and '93.7%' in m and '各任务对比' in m
    assert ui.js('document.querySelectorAll("#druns tbody tr").length') == 4


def test_filters_refetch(ui):
    ui.open('empty', view='dashboard')
    ui.wait('document.querySelectorAll(".chart canvas").length === 4')
    week = time.strftime('%Y-%m-%d', time.localtime(time.time() - 6 * 86400))
    ui.click('[data-seg="period"][data-v="p_week"]')
    time.sleep(0.3)
    assert calls(ui, 'dashboard')[-1][1] == {'since': week, 'until': None, 'task': None}
    ui.js('const s = document.querySelector("[data-v-sel=task]"); s.value = "transfer"; s.dispatchEvent(new Event("change", {bubbles: true}))')
    time.sleep(0.3)
    assert calls(ui, 'dashboard')[-1][1] == {'since': week, 'until': None, 'task': 'transfer'}


def test_exports(ui):
    ui.open('empty', view='dashboard')
    ui.wait('document.querySelectorAll(".chart canvas").length === 4')
    ui.click('[data-d="xlsx"]')
    ui.click('[data-png="c2"]')
    time.sleep(0.3)
    x, p = calls(ui, 'export')
    assert x[1] == 'xlsx' and x[2]['columns'][0] == '时间' and len(x[2]['rows']) == 4 and x[2]['rows'][0][1] == '请假录入'
    assert p[1] == 'png' and p[2]['dataurl'].startswith('data:image/png;base64,')


def test_snapshot_saved_listed_and_reopened(ui):
    ui.open('empty', view='dashboard')
    ui.wait('document.querySelectorAll(".chart canvas").length === 4')
    ui.click('[data-d="snap"]')
    ui.js('document.querySelector("#snapn").value = "12 月看板"')
    ui.click('dialog[open] .df .pri')
    ui.wait('CALLS.some(c => c[0] === "snapshot" && c[1] === "save")')
    s = calls(ui, 'snapshot')[0][2]
    assert s['name'] == '12 月看板' and s['view'] == 'dashboard' and s['filters']['period'] == 'p_month' and s['data']['kpi']['n'] == 1284
    ui.click('[data-view="history"]')
    ui.click('[data-htab="snaps"]')
    ui.wait('document.querySelector("#hbody").innerText.includes("12 月看板")')
    ui.click('[data-snap="1"]')
    ui.wait('document.querySelector("main").innerText.includes("AI 结论")')
    assert '12 月看板' in ui.text('main .head')


def test_history_drilldown_and_search(ui):
    ui.open('empty', view='history')
    ui.wait('document.querySelectorAll("#hbody tbody tr").length === 4')
    ui.click('[data-hrun="2"]')
    ui.wait('document.querySelector("#hbody").innerText.includes("Kinship 为空")')
    assert calls(ui, 'history_q')[-1][1] == {'kind': 'results', 'run': 2}
    ui.click('[data-h="back"]')
    ui.click('[data-htab="search"]')
    ui.js('document.querySelector("#hq").value = "910003"')
    ui.click('[data-h="search"]')
    time.sleep(0.3)
    assert calls(ui, 'history_q')[-1][1] == {'kind': 'search', 'q': '910003'}


def test_prompt_versions_switch_and_save(ui):
    ui.open('empty', view='prompts')
    ui.wait('document.querySelector("#ptext").value.includes("[D#]")')
    ui.click('[data-seg="pmod"][data-v="transfer"]')
    ui.wait('CALLS.some(c => c[0] === "prompts" && c[2].module === "transfer")')
    ui.click('[data-pv="1"]')
    ui.js('document.querySelector("#ptext").value = "新版本"')
    ui.click('[data-p="save"]')
    time.sleep(0.3)
    ops = [(c[1], c[2]) for c in calls(ui, 'prompts')]
    assert ('activate', {'module': 'transfer', 'id': 1}) in ops and ('save', {'module': 'transfer', 'text': '新版本'}) in ops


def test_period_uses_local_date(ui):
    # 历史库存的是本地时间；时间段起点必须按本地日期算（UTC 日期在巴西晚上 9 点后就是“明天”）
    from datetime import datetime, timedelta, timezone
    ui.t.send('Emulation.setTimezoneOverride', timezoneId='Pacific/Kiritimati')
    try:
        ui.open('empty', view='dashboard')
        ui.click('[data-seg="period"][data-v="p_today"]')
        time.sleep(0.3)
        today = datetime.now(timezone(timedelta(hours=14))).strftime('%Y-%m-%d')
        assert calls(ui, 'dashboard')[-1][1]['since'] == today
    finally:
        ui.t.send('Emulation.setTimezoneOverride', timezoneId='')


def test_dashboard_refetches_when_revisited(ui):
    # 跑完一批再回看板，要看到新数字
    ui.open('empty', view='dashboard')
    ui.wait('document.querySelectorAll(".chart canvas").length === 4')
    n = len(calls(ui, 'dashboard'))
    ui.click('[data-view="history"]')
    time.sleep(2.2)
    ui.click('[data-view="dashboard"]')
    time.sleep(0.3)
    assert len(calls(ui, 'dashboard')) == n + 1
