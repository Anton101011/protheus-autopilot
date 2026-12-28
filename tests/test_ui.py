"""界面：认流程、窗口数、切换语言不重启窗口、文字三语齐全、exe 自检。"""
import importlib.util
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
G = ROOT / 'tests' / 'golden'


@pytest.fixture(scope='module')
def root():
    import ttkbootstrap as tb      # 一个进程里反复建 Tk 偶尔找不到 tk.tcl → 整个文件共用一个窗口
    r = tb.Window(themename='bootstrap-light')
    yield r
    r.destroy()


@pytest.fixture
def app(tmp_path, monkeypatch, root):
    monkeypatch.setenv('PA_APPDIR', str(tmp_path / 'appdir'))
    spec = importlib.util.spec_from_file_location('pa_app', ROOT / 'app.pyw')
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    yield m, m.App(root)


def test_texts_complete():
    from engine import texts
    assert all(len(v) == 3 and all(x not in (None, '') for x in v) for v in {**texts.TX, **texts.TT}.values())


def test_detect_updates_header(app):
    m, a = app
    assert a.load(str(G / 'dependentes_in.xlsx'))
    a.build()
    assert a.task.ID == 'dependentes' and a.vars['mode'].get() == 'run' and a.vars['win'].get() == '4'
    assert a.load(str(G / 'afastamento_in.xlsx')) and a.task.ID == 'afastamento' and a.vars['mode'].get() == 'start'


def test_parallel_locked(app, tmp_path):
    import openpyxl
    m, a = app
    wb = openpyxl.Workbook()
    wb.active.append(['Filial', 'Matricula', 'Nome'])
    wb.active.append(['0101', '100100', 'TESTE'])
    f = tmp_path / 'r.xlsx'
    wb.save(f)
    assert a.load(str(f)) and a.task.ID == 'rescisao' and a.vars['win'].get() == '1'
    a.vars['win'].set('4')
    a.build()
    assert a.vars['win'].get() == '1'


def test_unknown_file(app, tmp_path, monkeypatch):
    import openpyxl
    m, a = app
    shown = []
    monkeypatch.setattr(m.messagebox, 'showerror', lambda *x: shown.append(x))
    wb = openpyxl.Workbook()
    wb.active.append(['foo'])
    wb.save(tmp_path / 'u.xlsx')
    assert not a.load(str(tmp_path / 'u.xlsx')) and 'Filial PARA' in shown[0][1]


def test_switch_lang_keeps_workers(app):
    m, a = app
    a.load(str(G / 'dependentes_in.xlsx'))
    fake = type('W', (), {'state': 'running', 'prog': None, 'armed': True, 'paused': False, 'tab': object(), 'page_url': None, 'log': []})()
    a.parts = [{'k': 1, 'ns': '_w1', 'path': '', 'mode': 'run', 'rows': [2, 3], 'res': None, 'fin': []}]
    a.workers = {1: fake}
    for lang in ('pt', 'en', 'zh'):
        a.set_lang(lang)
        assert a.workers[1] is fake and a.root.title() == a.t('title')


def test_transfer_page_builds(app, tmp_path, monkeypatch):
    """批量调动：保持 v2 模式（分组列表 + 复制 / 注入按钮），分好 2 组。"""
    m, a = app
    from tests.transfer.fixtures import make_xlsx
    monkeypatch.setattr(m, 'DESK', tmp_path)
    assert a.load(str(make_xlsx(tmp_path / 't.xlsx', 25))) and a.task.ID == 'transfer'
    a.build()
    assert a.tp.tree.get_children() == ('1', '2') and (tmp_path / 'Transfer_t').is_dir()
    a.set_lang('pt')                                                       # 换语言：分组和那行说明都还在
    assert a.tp.tree.get_children() == ('1', '2') and '25' in a.tp.info.cget('text')


def test_selftest_ok(tmp_path):
    out = tmp_path / 'st'
    r = subprocess.run([sys.executable, str(ROOT / 'app.pyw'), '--selftest', str(out), *map(str, sorted(G.glob('*_in.xlsx')))],
                       capture_output=True, text=True, encoding='utf-8', env={**os.environ, 'PA_APPDIR': str(tmp_path / 'ad')})
    txt = (out / 'selftest.txt').read_text(encoding='utf-8')
    assert r.returncode == 0 and txt.startswith('OK') and 'afastamento' in txt and 'dependentes' in txt, r.stderr + txt
