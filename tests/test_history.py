"""历史库（SQLite）+ 脱敏。"""
import sqlite3
import threading

import pytest

from engine.history import History
from engine.mask import Masker

ROWS = [(2, '100001', 'ok', 'ok', ''), (3, '100002', 'overlap', 'mid', 'Seq 2'), (4, '100003', 'fail', 'bad', 'erro')]


@pytest.fixture
def h(tmp_path):
    return History(tmp_path / 'h.db')


def test_save_run_upserts_and_queries(h):
    a = h.save_run('afastamento', r'D:\x\a.xlsx', 'start', '2026-12-01 08:00', '2026-12-01 09:00', ROWS)
    b = h.save_run('afastamento', r'D:\x\a.xlsx', 'start', '2026-12-01 08:00', '2026-12-01 09:30', ROWS[:2] + [(4, '100003', 'ok', 'ok', '')])
    assert a == b and len(h.runs()) == 1 and h.runs()[0]['bad'] == 0 and h.runs()[0]['ok'] == 2
    h.save_run('dependentes', r'D:\x\d.xlsx', 'run', '2026-12-03 10:00', '2026-12-03 10:20', ROWS[:1])
    assert [r['task'] for r in h.runs(task='dependentes')] == ['dependentes']
    assert len(h.runs(since='2026-12-02')) == 1 and len(h.results(a)) == 3
    assert h.search('100002')[0]['code'] == 'overlap'


def test_summary_by_period(h):
    h.save_run('afastamento', 'a.xlsx', 'start', '2026-12-01 08:00', '2026-12-01 09:00', ROWS)
    h.save_run('dependentes', 'd.xlsx', 'run', '2026-12-03 10:00', '2026-12-03 10:20', ROWS[:2])
    h.save_run('dependentes', 'old.xlsx', 'run', '2026-11-03 10:00', '2026-11-03 10:20', ROWS)
    s = h.summary('2026-12-01', '2026-12-31')
    assert s['kpi'] == {'n': 5, 'ok': 2, 'mid': 2, 'bad': 1, 'runs': 2, 'sec_per': pytest.approx((3600 + 1200) / 5)}
    assert s['daily'] == [{'day': '2026-12-01', 'task': 'afastamento', 'n': 3}, {'day': '2026-12-03', 'task': 'dependentes', 'n': 2}]
    assert sorted((r['task'], r['code'], r['n']) for r in s['reasons']) == [('afastamento', 'fail', 1), ('afastamento', 'overlap', 1), ('dependentes', 'overlap', 1)]
    assert {x['task']: x['n'] for x in s['by_task']} == {'afastamento': 3, 'dependentes': 2}
    assert h.summary('2026-12-01', '2026-12-31', task='dependentes')['kpi']['n'] == 2


def test_snaps_answers_prompts(h):
    i = h.snap_save('12 月看板', 'dashboard', {'since': '2026-12-01'}, {'kpi': 1}, 'AI 结论')
    assert h.snaps()[0]['name'] == '12 月看板' and h.snap_get(i)['data'] == {'kpi': 1}
    h.snap_del(i)
    assert h.snaps() == []
    h.answer_save('q?', 'a.', ['手册 · 准备'], 'dashboard')
    assert h.answers()[0]['sources'] == ['手册 · 准备']
    h.prompt_save('transfer', 'system', 'v1 text')
    h.prompt_save('transfer', 'system', 'v2 text')
    assert h.prompt('transfer', 'system') == 'v2 text' and [v['text'] for v in h.prompt_versions('transfer', 'system')] == ['v2 text', 'v1 text']
    h.prompt_activate(h.prompt_versions('transfer', 'system')[1]['id'])
    assert h.prompt('transfer', 'system') == 'v1 text'


def test_locked_db_retries(h, tmp_path):
    con = sqlite3.connect(tmp_path / 'h.db', check_same_thread=False)
    con.execute('BEGIN EXCLUSIVE')
    threading.Timer(0.5, con.rollback).start()
    assert h.save_run('rescisao', 'r.xlsx', 'run', '2026-12-05 08:00', '2026-12-05 08:10', ROWS[:1])


def test_mask_roundtrip_hides_everything():
    m = Masker(names=['MARIA DA SILVA SANTOS', 'João Pereira'])
    text = 'Linha 12: MARIA DA SILVA SANTOS (Matrícula 034302, CPF 123.456.789-09 / 98765432100), CID F32.1; joão pereira 100200'
    out = m.mask(text)
    for raw in ('MARIA', 'SILVA', '034302', '123.456.789-09', '98765432100', 'F32.1', 'joão', '100200'):
        assert raw.lower() not in out.lower(), (raw, out)
    assert 'Linha 12' in out
    assert m.unmask(out) == text.replace('joão pereira', 'João Pereira')
    assert m.mask({'k': ['034302']}) == {'k': [m.mask('034302')]}
