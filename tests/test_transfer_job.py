"""批量调动 B 模式：等你过滤 → 看到这组的人才注入 → 跑 → 读结果 → 核查 → 写回 → 下一组；暂停 / 跳过 / 浏览器关了退回队列。用假的浏览器标签页。"""
import json
from types import SimpleNamespace

import pytest

from engine import cdp, transfer_job
from engine.jobs import JobError
from engine.transfer_job import RUN_STATE, V_STATE, TransferJob
from tests.transfer.fixtures import make_xlsx


class FakeTab:
    def __init__(self):
        self.page = {'sel': False, 'hit': 0, 'main': False}
        self.run = [{'running': True, 'stage': 'round 1: tick', 'halted': False, 'top': False}]
        self.v = [{'running': True}]
        self.evals, self.closed, self.result_regs = [], False, None

    def eval(self, js, **kw):
        if self.closed:
            raise cdp.CDPError('closed')
        self.evals.append(js)
        if js.startswith(transfer_job.PROBE_TAG):
            return dict(self.page)
        if js == RUN_STATE:
            return self.run[0]
        if js == V_STATE:
            return self.v[0]
        if js == '__run.json()':
            g = self.group()
            return json.dumps({'kind': 'transfer_run', 'data': {str(g): {'group': g, 'done': self.result_regs, 'skip': [], 'failed': [],
                                                                         'pending': [], 'stage': 'done', 'end': 'x'}}})
        if js == '__v.json()':
            return json.dumps({'kind': 'transfer_verify', 'data': {r: {'status': '✅已转岗', 'detail': '0117 br_verde', 'time': 't'} for r in self.result_regs}})
        if js == transfer_job.LOGS:
            return ['[run] ok']
        return None

    def group(self):
        return next(int(js.split('第')[1].split('组')[0]) for js in reversed(self.evals) if js.startswith('// ===== 第'))

    def injected(self, kind):
        return [js for js in self.evals if ('window.__run = { start' if kind == 'run' else 'window.__v = { start') in js]

    def alive(self):
        return not self.closed

    def focus_emulation(self):
        pass


@pytest.fixture
def job(tmp_path, monkeypatch):
    monkeypatch.setenv('PA_APPDIR', str(tmp_path / 'ad'))
    clips = []
    ctx = SimpleNamespace(appdir=tmp_path / 'ad', desk=tmp_path, browsers={'chrome': 'c.exe'}, cfg={'lang': 'zh', 'browser': 'chrome'},
                          url='about:blank', save_cfg=lambda: None, on_written=lambda job, rows: None, clip=clips.append)
    j = TransferJob(ctx)
    j.clips, j.tabs = clips, {}
    monkeypatch.setattr(j, 'connect', lambda k, launch: j.tabs.setdefault(k, FakeTab()))
    j.load(make_xlsx(tmp_path / 'lista.xlsx', 25))
    return j


def steps(w, n=1):
    for _ in range(n):
        w.step()


def regs(job, g):
    return [p['reg'] for p in transfer_job.core.group_people(job.state_, g)]


def test_loads_two_groups(job):
    s = job.state()
    assert [g['g'] for g in s['groups']] == [1, 2] and s['info']['n'] == 25 and (job.ctx.desk / 'Transfer_lista').is_dir()


def test_waits_for_filter_and_never_injects_wrong_page(job):
    job.start(run=False)
    w, tab = job.workers[1], None
    steps(w)
    tab = job.tabs[1]
    assert w.state == 'need_filter' and w.g == 1 and "SRA->RA_CIC ==" in job.clips[-1]
    tab.page = {'sel': True, 'hit': 0, 'main': False}          # 勾选页开了，但过滤错了：里面没有这组的人
    steps(w, 3)
    assert w.state == 'need_filter' and not tab.injected('run')
    tab.page['hit'] = 20
    steps(w)
    assert len(tab.injected('run')) == 1 and any(js.startswith('__run.start') for js in tab.evals) and w.state == 'running'


def test_top_and_halt_states_and_continue(job):
    job.start(run=False)
    w = job.workers[1]
    steps(w)
    tab = job.tabs[1]
    tab.page = {'sel': True, 'hit': 20, 'main': False}
    steps(w)
    tab.run = [{'running': True, 'stage': 'wait', 'halted': False, 'top': True}]
    steps(w)
    assert w.state == 'top'
    tab.run = [{'running': True, 'stage': 'wait', 'halted': True, 'top': False}]
    steps(w)
    assert w.state == 'halted'
    job.act(1, 'continue')
    assert '__y.resume()' in tab.evals


def test_full_group_then_next(job):
    job.start(run=False)
    w = job.workers[1]
    steps(w)
    tab = job.tabs[1]
    tab.page = {'sel': True, 'hit': 20, 'main': False}
    steps(w)
    tab.result_regs = regs(job, 1)
    tab.run = [{'running': False, 'stage': 'done', 'halted': False, 'top': False}]
    tab.page = {'sel': False, 'hit': 0, 'main': False}
    steps(w)
    assert w.state == 'verify_wait' and job.state_['status'][regs(job, 1)[0]]['exec'].startswith('已提交')
    tab.page['main'] = True
    steps(w)
    assert len(tab.injected('verify')) == 1 and w.state == 'verifying'
    tab.v = [{'running': False}]
    steps(w)
    assert job.state_['status'][regs(job, 1)[0]]['verify'] == '✅已转岗'
    assert (job.work / 'lista_状态.xlsx').exists() and 1 in job.state_['done_groups']
    steps(w)
    assert w.g == 2 and w.state == 'need_filter'
    g1 = next(g for g in job.state()['groups'] if g['g'] == 1)
    assert g1['ok'] == 20 and g1['status'] == 'done'


def test_browser_closed_releases_group(job):
    job.start(run=False)
    w = job.workers[1]
    steps(w)
    tab = job.tabs[1]
    tab.page = {'sel': True, 'hit': 20, 'main': False}
    steps(w)
    tab.closed = True
    steps(w)
    assert w.state == 'paused' and w.g is None and job.queue[0] == 1
    del job.tabs[1]
    job.act(1, 'resume')
    steps(w)
    assert w.g == 1 and w.state == 'need_filter'


def test_skip_group_and_pause(job):
    job.start(run=False)
    w = job.workers[1]
    steps(w)
    job.act(1, 'skip')
    steps(w)
    assert w.g == 2 and 1 in job.state_['skipped_groups']
    job.act(1, 'pause')
    steps(w)
    assert w.state == 'paused'


def test_skip_regs_and_already_submitted(job):
    r = regs(job, 1)
    job.state_['status'][r[0]] = {'exec': '已提交 第1组 x'}
    job.set(skip=r[1])
    job.start(run=False)
    w = job.workers[1]
    steps(w)
    tab = job.tabs[1]
    tab.page = {'sel': True, 'hit': 20, 'main': False}
    steps(w)
    call = next(js for js in tab.evals if js.startswith('__run.start'))
    assert r[0] in call and r[1] in call


def test_all_done(job):
    job.state_['done_groups'] = [1, 2]
    job.start(run=False)
    w = job.workers[1]
    steps(w)
    assert w.state == 'done'


def test_paste_result_errors_are_friendly(job):
    with pytest.raises(JobError) as e:
        job.paste_result('Expecting value')
    assert e.value.code == 'bad_json'
    job.paste_result(json.dumps({'kind': 'transfer_verify', 'data': {regs(job, 1)[0]: {'status': '❌未转岗'}}}))
    assert job.state()['groups'][0]['no'] == 1


def test_bad_list_needs_confirm(job, tmp_path):
    p = make_xlsx(tmp_path / 'dup.xlsx', 3)
    import openpyxl
    wb = openpyxl.load_workbook(p)
    wb.active.append(list(next(wb.active.iter_rows(min_row=2, values_only=True))))
    wb.save(p)
    with pytest.raises(JobError) as e:
        job.load(p)
    assert e.value.code == 'bad_list' and e.value.kw['bad']
    job.load(p, force=True)
    assert job.state()['info']['bad'] == len(e.value.kw['bad'])


def test_redo_and_verify_pending(job):
    r = regs(job, 1)
    job.state_['status'][r[0]] = {'verify': '❌未转岗（只有原网点，在职）'}
    job.state_['status'][r[1]] = {'verify': '❓没搜到'}
    new = job.redo(['❌在职'])
    assert new == [3] and transfer_job.core.group_people(job.state_, 3)[0]['reg'] == r[0]
    js = job.verify_script(pending=True)
    assert r[1] in js and r[0] not in js


def test_empty_state_still_carries_rules(tmp_path, monkeypatch):
    # 还没载名单时设置框也要拿到规则，否则保存会把规则清空
    monkeypatch.setenv('PA_APPDIR', str(tmp_path / 'ad'))
    ctx = SimpleNamespace(appdir=tmp_path / 'ad', desk=tmp_path, browsers={}, cfg={'lang': 'zh', 'browser': ''}, url='about:blank',
                          save_cfg=lambda: None, on_written=lambda job, rows: None, clip=lambda s: None)
    s = TransferJob(ctx).state()
    assert s['n'] == 0 and s['cfg']['rules'] and s['cfg']['steps']['top'] == 'manual'
