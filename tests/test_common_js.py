"""web/common.js 的公共函数（无界面浏览器里跑）。"""
import pytest

from tasks import bundle_js
from tests.jsh import ev, open_page

BODY = "window.__t = { txt, norm, deepAll, vis, leaf, buttonIn, cap, inner, click1, waitFor, T, NS, loadS, saveS };"


@pytest.fixture(scope='module')
def tab():
    t = open_page('common.html')
    yield t
    t.close()


def load(tab, lang='zh', ns='_w1'):
    ev(tab, bundle_js(BODY, lang=lang, ns=ns))


def test_leaf_and_button(tab):
    load(tab)
    assert ev(tab, "__t.leaf().map(d => d.id)") == ['pop']
    assert ev(tab, "__t.cap(__t.buttonIn(__t.leaf()[0], /^cancel$/i))") == 'Cancel'
    assert ev(tab, "!!__t.buttonIn(document, /^hidden$/i)") is False      # 看不见的按钮不算


def test_click_reaches_inner_button(tab):
    load(tab)
    ev(tab, "window.clicks = []; __t.click1(__t.inner(__t.buttonIn(document, /^cancel$/i)))")
    assert ev(tab, "window.clicks") == ['Cancel']


def test_wait_for(tab):
    load(tab)
    assert ev(tab, "__t.waitFor(() => 5, 100)", wait=True) == 5
    assert ev(tab, "__t.waitFor(() => 0, 300)", wait=True) is None


def test_T_languages(tab):
    for lang, want in (('zh', '中'), ('en', 'en'), ('pt', 'pt')):
        load(tab, lang)
        assert ev(tab, "__t.T('中', 'en', 'pt')") == want


def test_store_namespaces(tab):
    ev(tab, "localStorage.clear()")
    load(tab, ns='_w1')
    ev(tab, "__t.saveS('k' + __t.NS, {2: {a: 1}})")
    load(tab, ns='_w2')
    assert ev(tab, "__t.NS") == '_w2'
    assert ev(tab, "JSON.stringify(__t.loadS('k' + __t.NS))") == '{}'
    assert ev(tab, "__t.loadS('k_w1')[2].a") == 1


def test_norm_txt(tab):
    load(tab)
    assert ev(tab, "__t.norm('  ana   maria ')") == 'ANA MARIA'
    assert ev(tab, "__t.txt(document.querySelector('span'))") == 'Hello popup'
