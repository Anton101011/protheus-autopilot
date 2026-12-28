"""共享队列：多个窗口抢同一份名单，不重复、不漏人、同一员工不拆开、掉线退回。"""
import json
import threading
import time

import pytest

from engine import cdp, runner
from engine.queue import Queue
from tests.test_runner import PAGE, wait


def test_no_dup_no_loss():
    q = Queue([[r] for r in range(2, 22)], size=3)
    got, lock = [], threading.Lock()

    def worker(k):
        while (rows := q.take(k)) is not None:
            with lock:
                got.extend(rows)
            q.finish(k, set(rows))
    ts = [threading.Thread(target=worker, args=(k,)) for k in (1, 2, 3)]
    [t.start() for t in ts]
    [t.join() for t in ts]
    assert sorted(got) == list(range(2, 22)) and q.left() == 0


def test_units_keep_employee():
    q = Queue([[2, 3, 4], [5], [6, 7]], size=2)
    assert q.take(1) == [2, 3, 4]          # 一个员工 3 行：整体给一个窗口，哪怕超过 size
    assert q.take(2) == [5, 6, 7]


def test_release_returns_unfinished():
    q = Queue([[r] for r in range(2, 8)], size=3)
    assert q.take(1) == [2, 3, 4]
    q.release(1, {2})                      # 窗口 1 掉线：3、4 没做完 → 退回队首
    assert q.take(2) == [3, 4, 5]
    q.finish(2, {3, 4, 5})
    assert q.take(1) == [6, 7] and q.left() == 2


def test_finish_requeues_once():
    q = Queue([[2], [3]], size=5)
    assert q.take(1) == [2, 3]
    q.finish(1, {2})                       # 3 被跳过 → 再给一次
    assert q.take(1) == [3]
    q.finish(1, set())                     # 第二次还没好 → 不再排队，算剩下的
    assert q.take(1) is None and q.dropped == [3]


def test_state_roundtrip():
    q = Queue([[2], [3, 4], [5]], size=2)
    q.take(1)
    q2 = Queue.load(json.loads(json.dumps(q.state())))
    assert q2.take(9) == [2, 3, 4] and q2.take(8) == [5]   # 领了没做完的，重开后退回队首


FAKE_Q = """(() => { const K = 'fq'; const res = JSON.parse(localStorage.getItem(K) || '{}'); const ctl = { running: false };
  window.__a = { ready: () => !!document.getElementById('grid'),
    progress: () => ({ running: ctl.running, cur: null, n: 10, done: Object.keys(res).length, counts: {}, fin: Object.keys(res).map(Number),
      json: JSON.stringify({ results: res }) }),
    start: async ({ rows }) => { ctl.running = true; for (const r of rows) { if (res[r]) continue; await new Promise((ok) => setTimeout(ok, 150));
      res[r] = { r, status: 'ok' }; localStorage.setItem(K, JSON.stringify(res)); } ctl.running = false; },
    stop: () => {} }; })();"""


def test_runner_queue_two_windows(tmp_path):
    exe = next(iter(cdp.find_browsers().values()), None)
    if not exe:
        pytest.skip('no Chrome/Edge')
    q = Queue([[r] for r in range(2, 12)], size=2)
    ws = [runner.Worker(k, FAKE_Q, None, exe, tmp_path / f'p{k}', cdp.free_port(), PAGE, tick=0.2, headless=True,
                        queue=q, cmd_for=lambda rows: f'window.__a.start({{rows: {rows}}});') for k in (1, 2)]
    [w.start() for w in ws]
    try:
        for w in ws:
            wait(w, lambda w=w: w.state == 'done', t=40)
        done = [set(json.loads(w.prog['json'])['results']) for w in ws]
        assert done[0] | done[1] == {str(r) for r in range(2, 12)} and not done[0] & done[1]
        assert all(done)                    # 两个窗口都分到了活
    finally:
        for w in ws:
            w.stop()
            w.close_browser()
