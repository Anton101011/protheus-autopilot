"""给界面用的接口：四个任务的状态、动作分发、出错给 code、AI 发出前脱敏 + 不相关问题不调用、导出、快照、提示词、看板汇总、exe 自检。"""
import json
import os
import subprocess
import sys
from pathlib import Path

import openpyxl
import pytest

from engine import ai, api as api_mod, jobs
from tests.test_jobs import FakeWorker
from tests.transfer.fixtures import make_xlsx

ROOT = Path(__file__).resolve().parents[1]
G = ROOT / 'tests' / 'golden'


@pytest.fixture
def api(tmp_path, monkeypatch):
    monkeypatch.setattr(jobs.runner, 'Worker', FakeWorker)
    monkeypatch.setattr(api_mod.cdp, 'find_browsers', lambda: {'chrome': 'chrome.exe'})
    a = api_mod.Api(appdir=tmp_path / 'ad', desk=tmp_path)
    a.clip = lambda text: None
    return a


def test_state_has_four_tasks(api):
    a = api
    a.tick()
    s = a.state()
    assert list(s['tasks']) == ['afastamento', 'dependentes', 'rescisao', 'transfer'] and s['lang'] in ('zh', 'pt', 'en')
    assert s['browsers'] == ['chrome'] and s['ai']['ready'] is False


def test_open_detects_task_and_dispatches(api, tmp_path):
    r = api.open_file(str(G / 'dependentes_in.xlsx'))
    assert r == {'ok': True, 'task': 'dependentes'}
    assert api.act('dependentes', 'set', {'win': 2})['ok']
    assert api.act('dependentes', 'start', {'arm': False})['ok']
    api.tick()
    assert len(api.state()['tasks']['dependentes']['cards']) == 2
    t = api.open_file(str(make_xlsx(tmp_path / 'lista.xlsx', 25)))
    assert t['task'] == 'transfer' and len(api.state_of('transfer')['groups']) == 2


def test_errors_are_codes(api, tmp_path):
    wb = openpyxl.Workbook()
    wb.active.append(['foo'])
    wb.save(tmp_path / 'u.xlsx')
    r = api.open_file(str(tmp_path / 'u.xlsx'))
    assert r['err'] == 'unknown' and 'Filial PARA' in r['kw']['need']
    assert api.act('afastamento', 'start', {})['err'] == 'no_xlsx'
    api.open_file(str(make_xlsx(tmp_path / 'lista.xlsx', 5)))
    assert api.act('transfer', 'paste_result', {'text': 'Expecting value'})['err'] == 'bad_json'


def test_ask_masks_and_gates(api, monkeypatch):
    sent = []
    monkeypatch.setattr(ai, 'ask', lambda cfg, q, ctx, lang, hist=(), system=None: sent.append((q, ctx, system)) or 'R#1 · ok [K1]')
    api.cfg['ai'] = {'provider': 'OpenAI', 'model': 'm', 'key': ai.protect('k')}
    api.open_file(str(G / 'afastamento_in.xlsx'))
    d = api.jobs['afastamento'].data[0]
    view = {'name': 'afastamento', 'rows': [{'reg': d['reg'], 'nome': d.get('nome', ''), 'cpf': '123.456.789-09'}]}
    r = api.ask(view, f"{d['reg']} 日期重叠怎么办", 'afastamento')
    q, ctx, system = sent[-1]
    assert d['reg'] not in q + ctx and '123.456.789-09' not in ctx and 'R#1' in q
    assert r['answer'].startswith(d['reg']) and r['sources'] and not r['blocked']
    assert 'Leave File flow' in system
    n = len(sent)
    r = api.ask({'name': 'afastamento'}, 'qual a capital da França', 'afastamento')
    assert r['blocked'] and len(sent) == n
    assert api.history_q({'kind': 'answers'})[0]['q'].endswith('日期重叠怎么办')


def test_answer_citing_a_retrieved_section_returns_it(api, monkeypatch):
    """回答里引用了检索到的那一段（真实 AI 的常态）时也要正常返回，不能抛错让界面卡在「思考中」。"""
    q, view = '被占用的记录怎么办?', {'name': 'dependentes'}
    cited = ai.Brain('dependentes').context(q, view)[1][0]['id']
    monkeypatch.setattr(ai, 'ask', lambda cfg, q, ctx, lang, hist=(), system=None: f'ok [{cited}]')
    api.cfg['ai'] = {'provider': 'OpenAI', 'model': 'm', 'key': ai.protect('k')}
    r = api.ask(view, q, 'dependentes')
    assert not r['blocked'] and [s['id'] for s in r['sources']] == [cited]


def test_unexpected_ask_error_is_logged_not_raised(api, monkeypatch):
    def boom(*a, **k):
        raise RuntimeError('boom')
    monkeypatch.setattr(ai, 'ask', boom)
    api.cfg['ai'] = {'provider': 'OpenAI', 'model': 'm', 'key': ai.protect('k')}
    r = api.ask({'name': 'dependentes'}, '被占用的记录怎么办?', 'dependentes')
    assert r == {'err': 'internal', 'kw': {'e': 'boom'}} and 'RuntimeError' in (api.appdir / 'error.log').read_text(encoding='utf-8')


def test_export_snapshot_prompts(api, tmp_path):
    p = api.export('xlsx', {'name': 'x', 'columns': ['a', 'b'], 'rows': [[1, 2]]}, str(tmp_path / 'x.xlsx'))
    assert openpyxl.load_workbook(p['path']).active['B2'].value == 2
    p = api.export('png', {'dataurl': 'data:image/png;base64,iVBORw0KGgo='}, str(tmp_path / 'c.png'))
    assert Path(p['path']).read_bytes().startswith(b'\x89PNG')
    i = api.snapshot('save', {'name': 's1', 'view': 'dashboard', 'filters': {}, 'data': {'k': 1}, 'answer': 'a'})['id']
    assert api.snapshot('get', {'id': i})['data'] == {'k': 1}
    assert api.prompts('get', {'module': 'transfer'})['system'].startswith('Transfers flow')
    api.prompts('save', {'module': 'transfer', 'text': 'NEW'})
    assert api.prompts('get', {'module': 'transfer'})['system'] == 'NEW' and len(api.prompts('versions', {'module': 'transfer'})) == 1


def test_written_results_go_to_history(api):
    api.open_file(str(G / 'dependentes_in.xlsx'))
    j = api.jobs['dependentes']
    api.act('dependentes', 'start', {})
    r = j.data[0]['row']
    j.parts[0]['res'] = json.dumps({'results': {str(r): {'status': '成功', 'fin': 1}}})
    assert api.act('dependentes', 'write', {})['ok']
    s = api.dashboard({})
    assert s['kpi']['n'] == 1 and s['kpi']['ok'] == 1 and api.history_q({'kind': 'runs'})[0]['task'] == 'dependentes'


def test_selftest_ok(tmp_path):
    out = tmp_path / 'st'
    r = subprocess.run([sys.executable, str(ROOT / 'app.py'), '--selftest', str(out), *map(str, sorted(G.glob('*_in.xlsx')))],
                       capture_output=True, text=True, encoding='utf-8', env={**os.environ, 'PA_APPDIR': str(tmp_path / 'ad')})
    txt = (out / 'selftest.txt').read_text(encoding='utf-8')
    assert r.returncode == 0 and txt.startswith('OK') and 'afastamento' in txt and 'ui=ok' in txt, r.stderr + txt


def test_rules_roundtrip_through_clipboard(api, monkeypatch):
    box = []
    monkeypatch.setattr(api_mod, 'clip_set', box.append)
    assert api.clipboard('{"x": 1}') == {'ok': True} and box == ['{"x": 1}']
    cfg = {**api.jobs['transfer'].cfg, 'rules': [{'re': 'Period To', 'action': 'stop', 'zh': '期间', 'pt': 'Período'}]}
    monkeypatch.setattr(api_mod, 'clip_get', lambda: json.dumps(cfg))
    assert api.act('transfer', 'cfg_paste').get('ok')
    assert api.jobs['transfer'].cfg['rules'][0]['re'] == 'Period To'
    monkeypatch.setattr(api_mod, 'clip_get', lambda: 'not json')
    assert api.act('transfer', 'cfg_paste')['err'] == 'bad_rules'


def test_pywebview_sees_only_methods(api):
    # pywebview 会递归遍历 js_api 的公开属性（包括 window 里的原生对象）→ 偶尔卡死、界面起不来；也不该把 hist / jobs 暴露给网页
    import inspect
    from webview import util
    names = [n for n in dir(api) if not n.startswith('_')]
    assert names and all(inspect.ismethod(getattr(api, n)) for n in names), [n for n in names if not inspect.ismethod(getattr(api, n))]
    assert {'state', 'act', 'ask', 'dashboard', 'prompt_modules'} <= set(names) and 'hist' not in names
    assert 'get_functions' in inspect.getsource(util.inject_pywebview)       # 这个保护依赖 pywebview 用 dir() 找接口


def test_history_names_masked_even_when_list_not_loaded(api, monkeypatch):
    # 历史页把以前运行的每行结果（家属的 key 就是姓名）、以前的 AI 回答发给 AI：这些名字现在没有载入，也必须打码
    sent = []
    monkeypatch.setattr(ai, 'ask', lambda cfg, q, ctx, lang, hist=(), system=None: sent.append((q, ctx)) or 'ok [D1]')
    api.cfg['ai'] = {'provider': 'OpenAI', 'model': 'm', 'key': ai.protect('k')}
    api.hist.save_run('dependentes', 'old.xlsx', 'run', '2026-11-01 09:00:00', '2026-11-01 10:00:00',
                      [(2, 'JOANA FICTICIA SOUZA', '待人工确认', 'mid', 'Kinship 为空')])
    rows = api.history_q({'kind': 'results', 'run': api.history_q({'kind': 'runs'})[0]['id']})
    view = {'name': 'history', 'tab': 'runs', 'rows': rows + [{'q': '为什么 Joana Ficticia Souza 待确认', 'a': '…'}]}
    api.ask(view, '这次运行哪些人待人工确认', 'dashboard')
    q, ctx = sent[-1]
    assert 'JOANA' not in (q + ctx).upper() and 'P#' in ctx
