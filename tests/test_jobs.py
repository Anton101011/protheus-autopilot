"""Job（界面无关的任务调度）：认流程后的默认值、并行锁、选择范围、两个任务互不干扰、会话续存、写回钩子、state 字段。"""
from pathlib import Path
from types import SimpleNamespace

import openpyxl
import pytest

import tasks
from engine import jobs
from engine.jobs import Job, JobError

G = Path(__file__).resolve().parent / 'golden'


class FakeWorker:
    def __init__(self, k, script, cmd, exe, profile, port, url, **kw):
        self.k, self.profile, self.port, self.kw = k, profile, port, kw
        self.state, self.prog, self.armed, self.paused, self.tab, self.page_url, self.log = 'connecting', None, kw['armed'], False, None, None, []
        self.calls = []

    def start(self):
        self.calls.append('start')

    def is_alive(self):
        return True

    def pause(self):
        self.calls.append('pause')
        self.paused = True

    def stop(self):
        self.calls.append('stop')

    def go(self):
        self.calls.append('go')

    def resume(self):
        self.calls.append('resume')

    def reopen(self):
        self.calls.append('reopen')


@pytest.fixture
def ctx(tmp_path, monkeypatch):
    monkeypatch.setattr(jobs.runner, 'Worker', FakeWorker)
    written = []
    c = SimpleNamespace(appdir=tmp_path / 'ad', browsers={'chrome': 'chrome.exe'}, cfg={'lang': 'zh', 'browser': 'chrome'}, url='about:blank',
                        save_cfg=lambda: None, on_written=lambda job, chunks: written.append((job.task.ID, chunks)))
    c.written = written
    return c


def job(ctx, tid, xlsx):
    t = next(x for x in tasks.ALL if x.ID == tid)
    j = Job(t, ctx)
    j.load(str(xlsx))
    return j


def test_defaults_follow_task(ctx):
    d = job(ctx, 'dependentes', G / 'dependentes_in.xlsx')
    a = job(ctx, 'afastamento', G / 'afastamento_in.xlsx')
    assert (d.opts['mode'], d.opts['win'], a.opts['mode']) == ('run', '4', 'start')


def test_parallel_locked(ctx, tmp_path):
    wb = openpyxl.Workbook()
    wb.active.append(['Filial', 'Matricula', 'Nome'])
    wb.active.append(['0101', '100100', 'TESTE'])
    wb.save(tmp_path / 'r.xlsx')
    r = job(ctx, 'rescisao', tmp_path / 'r.xlsx')
    r.set(win=4)
    assert r.opts['win'] == '1'


def test_selection_and_errors(ctx):
    d = job(ctx, 'dependentes', G / 'dependentes_in.xlsx')
    rows = [x['row'] for x in d.data]
    d.set(**{'from': rows[1], 'limit': 2})
    assert [x['row'] for x in d.selection()] == rows[1:3]
    d.set(rows='abc')
    with pytest.raises(JobError) as e:
        d.selection()
    assert e.value.code == 'bad_num'
    d.set(rows='', **{'from': 99999, 'limit': ''})
    with pytest.raises(JobError) as e:
        d.start()
    assert e.value.code == 'none_sel'


def test_two_tasks_isolated(ctx):
    """请假和家属同时跑：端口段、浏览器配置目录、会话文件都不同。"""
    a, d = job(ctx, 'afastamento', G / 'afastamento_in.xlsx'), job(ctx, 'dependentes', G / 'dependentes_in.xlsx')
    a.set(win=2)
    d.set(win=2)
    a.start(), d.start()
    pa, pd = {w.port for w in a.workers.values()}, {w.port for w in d.workers.values()}
    assert pa == {9501, 9502} and pd == {9511, 9512}
    assert {w.profile.name for w in a.workers.values()} == {'afastamento_w1', 'afastamento_w2'}
    assert a.session != d.session and a.session.exists() and d.session.exists()
    assert a.parts[0]['path'] != d.parts[0]['path']


def test_regen_needs_confirm(ctx):
    d = job(ctx, 'dependentes', G / 'dependentes_in.xlsx')
    d.start()
    d.parts[0]['fin'] = [d.data[0]['row']]
    d.set(limit=1)
    with pytest.raises(JobError) as e:
        d.start()
    assert e.value.code == 'regen'
    d.start(force=True)
    assert len(d.parts[0]['rows']) == 1


def test_session_restore_reconnects_without_starting(ctx):
    d = job(ctx, 'dependentes', G / 'dependentes_in.xlsx')
    d.set(win=2)
    d.start(arm=False)
    d2 = Job(d.task, ctx)
    d2.restore()
    assert d2.xlsx == d.xlsx and len(d2.parts) == 2
    assert all(w.kw['launch'] is False and w.kw['armed'] is False for w in d2.workers.values())


def test_state_fields_and_write_hook(ctx):
    d = job(ctx, 'dependentes', G / 'dependentes_in.xlsx')
    d.start()
    s = d.state()
    assert {'id', 'xlsx', 'n', 'modes', 'parallel', 'opts', 'sel', 'cards', 'total', 'last', 'msg', 'busy'} <= set(s)
    assert s['cards'][0]['st'] == 'connecting' and s['total']['n'] == len(d.data)
    d.parts[0]['res'] = '{"results": {}}'
    path, summary = d.write()
    assert Path(path).exists() and ctx.written == [('dependentes', ['{"results": {}}'])]


def test_paste_bad_json(ctx):
    d = job(ctx, 'dependentes', G / 'dependentes_in.xlsx')
    d.start()
    with pytest.raises(JobError) as e:
        d.paste_part(1, 'not json')
    assert e.value.code == 'bad_json'
