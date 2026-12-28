"""历史库 · histórico（SQLite，只在本机 %APPDATA%）：每次运行、每行结果、快照、AI 回答、提示词版本。被别的进程锁住 → 等一会儿重试。"""
import json
import sqlite3
import threading
import time
from datetime import datetime

SCHEMA = """
create table if not exists runs(id integer primary key, task, xlsx, mode, started, ended, n, ok, mid, bad, unique(task, xlsx, mode, started));
create table if not exists results(run integer, row, key, code, tier, detail, primary key(run, row));
create table if not exists snaps(id integer primary key, name, view, filters, data, answer, at);
create table if not exists answers(id integer primary key, q, a, sources, view, at);
create table if not exists prompts(id integer primary key, module, name, text, at, active);
create index if not exists results_key on results(key);
"""


class History:
    def __init__(self, path):
        self.path, self.lock = str(path), threading.Lock()
        self._do(lambda c: c.executescript(SCHEMA))

    def _do(self, fn, tries=40):
        for i in range(tries):
            try:
                with self.lock, sqlite3.connect(self.path, timeout=0.2) as c:
                    c.row_factory = sqlite3.Row
                    return fn(c)
            except sqlite3.OperationalError as e:
                if 'locked' not in str(e) or i == tries - 1:
                    raise
                time.sleep(0.1)

    def _all(self, sql, *a):
        return [dict(r) for r in self._do(lambda c: c.execute(sql, a).fetchall())]

    # ---------- 运行 ----------
    def save_run(self, task, xlsx, mode, started, ended, rows):
        """rows = [(行号, key, 状态码, ok|mid|bad, 说明)]。同一个 (任务, 文件, 模式, 开始时间) 覆盖更新。返回 run id。"""
        cnt = {t: sum(1 for r in rows if r[3] == t) for t in ('ok', 'mid', 'bad')}

        def fn(c):
            c.execute('insert into runs(task, xlsx, mode, started, ended, n, ok, mid, bad) values(?,?,?,?,?,?,?,?,?) on conflict do update set '
                      'ended=excluded.ended, n=excluded.n, ok=excluded.ok, mid=excluded.mid, bad=excluded.bad',
                      (task, str(xlsx), mode, started, ended, len(rows), cnt['ok'], cnt['mid'], cnt['bad']))
            rid = c.execute('select id from runs where task=? and xlsx=? and mode=? and started=?', (task, str(xlsx), mode, started)).fetchone()[0]
            c.execute('delete from results where run=?', (rid,))
            c.executemany('insert into results values(?,?,?,?,?,?)', [(rid, *r) for r in rows])
            return rid
        return self._do(fn)

    def runs(self, task=None, since=None, until=None, q=None):
        w, a = self._where(task, since, until)
        if q:
            w, a = w + ' and xlsx like ?', a + [f'%{q}%']
        return self._all(f'select * from runs where {w} order by started desc', *a)

    def results(self, run):
        return self._all('select * from results where run=? order by row', run)

    def names(self):
        """以前运行里出现过的姓名（key 里有字母的）：发给 AI 之前一起打码。"""
        return {r['key'] for r in self._all("select distinct key from results where key glob '*[A-Za-z]*'")}

    def search(self, key):
        return self._all('select r.*, runs.task, runs.xlsx, runs.started from results r join runs on runs.id=r.run where r.key=? or r.detail like ? '
                         'order by runs.started desc limit 200', key, f'%{key}%')

    @staticmethod
    def _where(task, since, until, p=''):
        w, a = ['1=1'], []
        if task:
            w, a = w + [f'{p}task=?'], a + [task]
        if since:
            w, a = w + [f'{p}started>=?'], a + [since]
        if until:
            w, a = w + [f'{p}started<=?'], a + [until + ' 99']
        return ' and '.join(w), a

    def summary(self, since=None, until=None, task=None):
        """看板用：KPI、每天每个任务的量、待确认 / 失败原因前 10、各任务合计。数字全部由这里算，不经过 AI。"""
        w, a = self._where(task, since, until, 'runs.')
        k = self._all(f'select count(*) runs, sum(n) n, sum(ok) ok, sum(mid) mid, sum(bad) bad, sum((julianday(ended)-julianday(started))*86400) sec '
                      f'from runs where {w}', *a)[0]
        n = k['n'] or 0
        kpi = {'n': n, 'ok': k['ok'] or 0, 'mid': k['mid'] or 0, 'bad': k['bad'] or 0, 'runs': k['runs'], 'sec_per': (k['sec'] or 0) / n if n else 0}
        return {'kpi': kpi,
                'daily': self._all(f'select substr(started,1,10) day, task, sum(n) n from runs where {w} group by day, task order by day, task', *a),
                'reasons': self._all(f'select runs.task, code, count(*) n from results join runs on runs.id=results.run where {w} and tier!=\'ok\' '
                                     f'group by runs.task, code order by n desc limit 10', *a),
                'by_task': self._all(f'select task, sum(n) n, sum(ok) ok, sum(mid) mid, sum(bad) bad from runs where {w} group by task order by task', *a)}

    # ---------- 快照 / AI 回答 ----------
    def snap_save(self, name, view, filters, data, answer=''):
        return self._do(lambda c: c.execute('insert into snaps(name, view, filters, data, answer, at) values(?,?,?,?,?,?)',
                                            (name, view, json.dumps(filters, ensure_ascii=False), json.dumps(data, ensure_ascii=False),
                                             answer, _now())).lastrowid)

    def snaps(self):
        return self._all('select id, name, view, filters, answer, at from snaps order by id desc')

    def snap_get(self, i):
        r = self._all('select * from snaps where id=?', i)[0]
        return {**r, 'filters': json.loads(r['filters']), 'data': json.loads(r['data'])}

    def snap_del(self, i):
        self._do(lambda c: c.execute('delete from snaps where id=?', (i,)))

    def answer_save(self, q, a, sources, view):
        self._do(lambda c: c.execute('insert into answers(q, a, sources, view, at) values(?,?,?,?,?)',
                                     (q, a, json.dumps(sources, ensure_ascii=False), view, _now())))

    def answers(self, limit=200):
        return [{**r, 'sources': json.loads(r['sources'])} for r in self._all('select * from answers order by id desc limit ?', limit)]

    # ---------- 提示词版本 ----------
    def prompt_save(self, module, name, text):
        def fn(c):
            c.execute('update prompts set active=0 where module=? and name=?', (module, name))
            return c.execute('insert into prompts(module, name, text, at, active) values(?,?,?,?,1)', (module, name, text, _now())).lastrowid
        return self._do(fn)

    def prompt(self, module, name):
        r = self._all('select text from prompts where module=? and name=? and active=1', module, name)
        return r[0]['text'] if r else None

    def prompt_versions(self, module, name):
        return self._all('select * from prompts where module=? and name=? order by id desc', module, name)

    def prompt_activate(self, i):
        def fn(c):
            m, n = c.execute('select module, name from prompts where id=?', (i,)).fetchone()
            c.execute('update prompts set active=(id=?) where module=? and name=?', (i, m, n))
        self._do(fn)


def _now():
    return datetime.now().strftime('%Y-%m-%d %H:%M:%S')
