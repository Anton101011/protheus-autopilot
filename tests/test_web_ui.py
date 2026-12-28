"""网页界面（无界面 Chrome + 假 api，数据是假的）：侧边栏、任务卡片、调动等你过滤、AI 抽屉读当前页面、三语齐全、不用 emoji 当图标、焦点框。"""
import json
import re
import time
from pathlib import Path

import pytest

from engine import cdp

ROOT = Path(__file__).resolve().parents[1]
BR = cdp.find_browsers()
pytestmark = pytest.mark.skipif(not BR, reason='no Chrome/Edge')
FAKE = (Path(__file__).with_name('ui_fake.js')).read_text(encoding='utf-8')
EMOJI = re.compile('[\U0001F300-\U0001FAFF☀-➿⭐✅❌❓⚠]')


@pytest.fixture(scope='module')
def tab(tmp_path_factory):
    t = cdp.Tab.launch(next(iter(BR.values())), cdp.free_port(), tmp_path_factory.mktemp('prof'), headless=True)
    t.send('Page.enable')
    t.send('Emulation.setDeviceMetricsOverride', width=1360, height=880, deviceScaleFactor=1, mobile=False)
    yield t
    t.close()


class UI:
    def __init__(self, t):
        self.t = t

    def open(self, scn='empty', lang='zh', view=None):
        pre = f'window.SCN = {json.dumps(scn)}; window.LANG = {json.dumps(lang)};' + (f'localStorage.setItem("view", {json.dumps(view)});' if view else '')
        r = self.t.send('Page.addScriptToEvaluateOnNewDocument', source=pre + FAKE)
        self.t.send('Page.navigate', url=(ROOT / 'ui' / 'index.html').as_uri())
        self.wait('window.__booted === true')
        self.t.send('Page.removeScriptToEvaluateOnNewDocument', identifier=r['identifier'])
        time.sleep(0.3)
        return self

    def js(self, e):
        return self.t.eval(e, await_promise=True)

    def wait(self, cond, sec=10):
        end = time.time() + sec
        while time.time() < end:
            try:
                if self.t.eval(f'!!({cond})'):
                    return True
            except cdp.CDPError:
                pass
            time.sleep(0.1)
        raise AssertionError('timeout: ' + cond)

    def text(self, sel='body'):
        return self.js(f'document.querySelector({json.dumps(sel)}).innerText')

    def click(self, sel):
        self.js(f'document.querySelector({json.dumps(sel)}).click()')
        time.sleep(0.25)


@pytest.fixture
def ui(tab):
    return UI(tab)


def test_i18n_complete():
    s = (ROOT / 'ui' / 'i18n.js').read_text(encoding='utf-8')
    d = json.loads(s[s.index('{'):s.rindex('}') + 1])
    bad = [k for k, v in d.items() if len(v) != 3 or (k != 'e_cancel' and not all(v))]
    assert not bad, bad


def test_sidebar_and_views(ui):
    ui.open()
    nav = ui.text('nav')
    for w in ('请假录入', '家属导入', '离职勾选', '批量调动', '看板', '历史记录', '提示词'):
        assert w in nav
    ui.click('[data-view="dependentes"]')
    assert '还没选文件' in ui.text('main') and ui.js('localStorage.getItem("view")') == 'dependentes'
    ui.click('[data-view="history"]')
    assert '运行' in ui.text('main')


def test_running_cards(ui):
    ui.open('running', view='dependentes')
    m = ui.text('main')
    assert m.count('运行中') >= 4 and '52/96' in m and '正在第 54 行' in m and '剩余约 17:46' in m
    assert ui.js('document.querySelectorAll(".wcard").length') == 4
    ui.click('.wcard [data-a="pause"]')
    assert ui.js('CALLS.some(c => c[0] === "act" && c[2] === "card" && c[3].a === "pause" && c[3].k === 1)')


def test_stalled_and_done_states(ui):
    ui.open('stalled', view='dependentes')
    assert '卡住了' in ui.text('main') and ui.js('!!document.querySelector(".wcard.bad")')
    ui.open('done', view='dependentes')
    assert ui.text('main').count('完成') >= 4 and 'Dependentes_demo_resultado.xlsx' in ui.text('main')


def test_transfer_waits_for_filter(ui):
    ui.open('transfer_filter', view='transfer')
    m = ui.text('main')
    assert '等你过滤' in m and '第 9 组' in m and '粘贴过滤器' in m
    assert ui.js('document.querySelectorAll("#groups tbody tr").length') == 14
    ui.click('[data-ta="refilter"]')
    ui.click('[data-ta="skip"]')
    calls = ui.js('JSON.stringify(CALLS.filter(c => c[2] === "card").map(c => c[3].a))')
    assert json.loads(calls) == ['refilter', 'skip']
    ui.open('transfer_top', view='transfer')
    assert 'Period To' in ui.text('main')


def test_ai_drawer_reads_view(ui):
    ui.open('running', view='dependentes')
    ui.click('#fab')
    assert ui.js('document.querySelector("#drawer").classList.contains("open")') and '家属导入' in ui.text('#drawer')
    ui.js('document.querySelector("#ai-q").value = "待人工确认的有哪些原因？"')
    ui.click('#ai-send')
    ui.wait('document.querySelector("#chat").innerText.includes("1,284")')
    view = json.loads(ui.js('JSON.stringify(CALLS.find(c => c[0] === "ask")[1])'))
    assert view['name'] == 'dependentes' and view['total']['done'] == 52 and len(view['cards']) == 4
    assert '维护规则' in ui.text('#chat')
    ui.js('document.querySelector("#ai-q").value = "今天天气怎么样"')
    ui.click('#ai-send')
    ui.wait('document.querySelector("#chat").innerText.includes("不乱猜")')


def test_ai_answer_never_stuck_on_thinking(ui):
    """后端报错 / 桥接失败也要把「思考中」换成错误；连着问两个，回答各回各的位置。"""
    ui.open('running', view='dependentes')
    ui.click('#fab')
    ui.js("""window.FAKE_API.ask = (v, q) => q === 'boom' ? Promise.reject(new Error('bridge down'))
      : new Promise((r) => setTimeout(() => r({ blocked: false, answer: 'ans-' + q, sources: [] }), q === 'slow' ? 600 : 50))""")
    for q in ('boom', 'slow', 'fast'):
        ui.js(f'document.querySelector("#ai-q").value = "{q}"')
        ui.click('#ai-send')
    ui.wait('document.querySelector("#chat").innerText.includes("ans-slow")')
    msgs = ui.js('[...document.querySelectorAll("#chat .msg")].map(m => m.innerText.trim().split("\\n")[0])')
    assert msgs == ['boom', '出错了，详情已记到 error.log：bridge down', 'slow', 'ans-slow', 'fast', 'ans-fast']


def test_languages(ui):
    for lang, title, word in (('pt', 'Protheus Piloto Automático', 'Painel'), ('en', 'Protheus Autopilot', 'Dashboard')):
        ui.open('running', lang, view='dependentes')
        assert title in ui.text('aside') and word in ui.text('nav')
        assert lang != 'en' or 'Running' in ui.text('main')


def test_no_emoji_icons_and_focus_ring(ui):
    ui.open('running', view='dependentes')
    chrome = ui.js('[...document.querySelectorAll("nav, button, .btn")].map(e => e.innerText).join(" ")')
    assert not EMOJI.search(chrome), EMOJI.findall(chrome)
    assert ui.js('document.querySelectorAll("nav svg").length') >= 7
    css = (ROOT / 'ui' / 'app.css').read_text(encoding='utf-8')
    assert ':focus-visible' in css and 'prefers-reduced-motion' in css


def test_settings_dialog_saves(ui):
    ui.open()
    ui.click('#btn-settings')
    assert ui.js('document.querySelector("dialog[open]") !== null')
    ui.click('dialog[open] [data-tab="ai"]')
    assert 'API key' in ui.text('dialog[open]')
    ui.click('dialog[open] [data-tab="transfer"]')
    assert ui.js('[...document.querySelectorAll("#rules input")].some(i => i.value.includes("Confirm transfer"))')
    assert ui.js('document.querySelector("[data-step=top]").disabled')
    ui.click('dialog[open] [data-tab="general"]')
    ui.js('document.querySelector("#set-lang").value = "pt"')
    ui.click('dialog[open] #set-save')
    assert ui.js('CALLS.some(c => c[0] === "settings" && c[1] && c[1].lang === "pt")')


@pytest.mark.parametrize('view', ['dashboard', 'history', 'prompts'])
def test_data_views_boot_when_remembered(ui, view):
    # 上次停在数据页，重开时也要能启动（views.js 在 app.js 之后加载）
    ui.open('empty', view=view)
    assert ui.text('main').strip()


def test_index_assets_inside_ui():
    # exe 里 pywebview 以 ui/ 为根目录提供文件，../ 出去的图片会裂
    html = (ROOT / 'ui' / 'index.html').read_text(encoding='utf-8')
    refs = re.findall(r'(?:src|href)="([^"#:]+)"', html)
    assert refs and all('..' not in r and (ROOT / 'ui' / r).exists() for r in refs), refs


def test_boots_when_pywebview_ready_already_fired(tab):
    # 真实 exe：pywebviewready 可能在 app.js 注册监听之前就发过了 → 界面要自己发现 api 已经在
    pre = 'window.SCN = "empty"; window.LANG = "zh";' + FAKE + ';window.pywebview = { api: window.FAKE_API }; delete window.FAKE_API;'
    r = tab.send('Page.addScriptToEvaluateOnNewDocument', source=pre)
    tab.send('Page.navigate', url=(ROOT / 'ui' / 'index.html').as_uri())
    try:
        UI(tab).wait('window.__booted === true', sec=5)
    finally:
        tab.send('Page.removeScriptToEvaluateOnNewDocument', identifier=r['identifier'])
