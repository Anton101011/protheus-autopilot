"""假数据测试（不含任何真实员工信息）：python -m pytest tests -q"""
import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import openpyxl
import pytest

from tasks.afastamento import core, task  # noqa: E402

HEAD = ['Lote', 'Matrícula', 'Colaborador', 'Tipo LG', 'Código Ausência', 'Código Verba', 'Data Afastamento', 'Dias', 'Data Fim',
        'Nº Sequência', 'CID', 'Motivo Afast. (03)', 'Status', 'Avisos', 'Linha CSV']


@pytest.fixture
def xlsx(tmp_path):
    wb = openpyxl.Workbook()
    wb.active.title = 'Resumo'
    ws = wb.create_sheet('Lançamentos')
    ws.append(HEAD)
    ws.append([1, '000101', 'FULANO A', 'x', '004', '103', datetime(2026, 11, 28), 4, datetime(2026, 12, 1), '1', 'r51', '03', 'PRONTO', None, 1])
    ws.append([1, '102', 'FULANO B', 'x', 4, '103', '20/11/2026', 5, '24/11/2026', '1', None, '03', 'PRONTO', None, 2])
    ws.append([2, '000103', 'FULANO C', 'x', '004', '103', datetime(2026, 11, 2), 1, datetime(2026, 11, 2), '1', 'B301', '03', 'ERRO', None, 3])
    ws.append([2, '000104', 'FULANO D', 'x', '004', '103', datetime(2026, 11, 3), 2, datetime(2026, 11, 4), '1', 'B301', '03', 'PRONTO', None, 4])
    ex = wb.create_sheet('Execução')
    ex.append(['Lote', 'Matrícula', 'Colaborador', 'Status', 'Detalhe', 'Data/hora'])
    p = tmp_path / 'fila.xlsx'
    wb.save(p)
    return p


def test_read(xlsx):
    d = core.read_xlsx(xlsx)
    assert [x['r'] for x in d] == [2, 3, 5]          # ERRO skipped
    assert d[0] == {'r': 2, 'lote': 1, 'reg': '000101', 'nome': 'FULANO A', 'aus': '004', 'ini': '2026-11-28', 'fim': '2026-12-01', 'dias': 4, 'cid': 'R51'}
    assert d[1]['reg'] == '000102' and d[1]['aus'] == '004' and d[1]['ini'] == '2026-11-20' and d[1]['cid'] == ''


def test_missing_column(tmp_path):
    wb = openpyxl.Workbook()
    wb.active.title = 'Lançamentos'
    wb.active.append(['Lote', 'Matrícula'])
    wb.save(tmp_path / 'x.xlsx')
    with pytest.raises(ValueError, match='CID'):
        core.read_xlsx(tmp_path / 'x.xlsx')






def test_writeback(xlsx, tmp_path):
    text = json.dumps({'tool': 'protheus-afastamento', 'v': 6,
                       'results': {'2': {'r': 2, 'status': 'ok', 'det': 'Seq 012', 't': 't1'}, '3': {'r': 3, 'status': '失败', 'det': 'boom', 't': 't2'}},
                       'check': {'3': {'st': '❌没录', 'det': 'none', 't': 't3'}, '5': {'st': 'diff', 'det': 'days', 't': 't4'}}})
    out, stats = core.writeback(xlsx, text, 'pt')
    assert out.name == 'fila_resultado.xlsx' and stats == {'✅ Lançado': 1, '❌ Falhou': 1}
    wb = openpyxl.load_workbook(out)
    ws = wb['Lançamentos']
    head = [c.value for c in ws[1]]
    assert head[-4:] == ['Resultado TOTVS', 'Detalhe TOTVS', 'Conferência', 'Detalhe conferência']
    assert ws.cell(2, len(head) - 3).value == '✅ Lançado'
    assert ws.cell(3, len(head) - 1).value == '❌ Não lançado'
    assert ws.cell(5, len(head) - 1).value == '⚠ Divergente'
    ex = [list(r) for r in wb['Execução'].iter_rows(values_only=True)]
    assert ex[0][:6] == ['Lote', 'Matrícula', 'Colaborador', 'Status', 'Detalhe', 'Data/hora']
    assert [r[6] for r in ex[1:]] == [2, 3, 5]
    assert ex[1][:6] == [1, '000101', 'FULANO A', '✅ Lançado', 'Seq 012', 't1']
    # 原文件不动 · original untouched
    assert 'Resultado TOTVS' not in [c.value for c in openpyxl.load_workbook(xlsx)['Lançamentos'][1]]
    # 再写一次不会重复加列 · idempotent
    out2, _ = core.writeback(out, text, 'zh', out)
    assert [c.value for c in openpyxl.load_workbook(out2)['Lançamentos'][1]].count('Resultado TOTVS') == 1


def test_bad_json(xlsx):
    with pytest.raises(Exception):
        core.writeback(xlsx, 'hello', 'zh')




def test_overlap_label(xlsx):
    text = json.dumps({'results': {'2': {'status': 'overlap', 'det': 'Seq 001', 't': ''}}})
    out, stats = core.writeback(xlsx, text, 'en')
    assert stats == {'⚠ Overlap': 1}
    ws = openpyxl.load_workbook(out)['Lançamentos']
    head = [c.value for c in ws[1]]
    assert ws.cell(2, head.index('Resultado TOTVS') + 1).fill.fgColor.rgb.endswith('FFF2CC')


# ---------- v7 ----------
def _rec(r, reg):
    return {'r': r, 'lote': 1, 'reg': reg, 'nome': 'X', 'aus': '004', 'ini': '2026-11-01', 'fim': '2026-11-01', 'dias': 1, 'cid': ''}






def test_parse_merge_and_stale_check():
    a = json.dumps({'results': {'2': {'status': 'fail', 'det': 'x', 't': '16/12/2026, 10:00:00'}},
                    'check': {'2': {'st': 'missing', 'det': 'none', 't': '16/12/2026, 11:00:00'}}})
    b = json.dumps({'results': {'2': {'status': 'ok', 'det': 'y', 't': '16/12/2026, 12:00:00'}, '3': {'status': 'ok', 'det': 'z', 't': ''}},
                    'check': {'3': {'st': 'ok', 'det': 'fine', 't': '16/12/2026, 13:00:00'}}})
    res, chk = core.parse_results([a, b])
    assert res[2]['status'] == 'ok' and 2 not in chk          # 核对之后重跑成功 → 旧核对作废
    assert chk[3]['st'] == 'ok'
    res, chk = core.parse_results(a)
    assert chk[2]['st'] == 'missing'                          # 核对更晚 → 保留


def test_to_pt_and_advice():
    assert core.to_pt('系统已有 004 11/28/2026（Sequence 036），没新增') == 'Já existia no sistema: 004 11/28/2026 (Sequence 036), nada incluído'
    assert core.to_pt('Seq 001, 11/21/2026, 2 天 → 11/22/2026') == 'Seq 001, 11/21/2026, 2 dias → 11/22/2026'
    assert core.to_pt('already English') == 'already English'
    assert 'RH' in core.advice('CID U109 直接输入也没成功')[0]
    assert 'demissão' in core.advice('Unable to register leave with date later than employee dismissal')[1]


def test_writeback_v7_sheets(xlsx):
    t1 = json.dumps({'results': {'2': {'status': 'ok', 'det': 'Seq 001, 11/28/2026, 4 天 → 12/01/2026', 't': ''}}})
    t2 = json.dumps({'results': {'3': {'status': 'overlap', 'det': '和已有记录 Seq 001（004 11/20/2026~11/21/2026）日期重叠，没新增', 't': ''},
                                 '5': {'status': 'fail', 'det': 'CID B301 直接输入也没成功: ', 't': ''}}})
    out, stats = core.writeback(xlsx, [t1, t2], 'zh')
    wb = openpyxl.load_workbook(out)
    assert wb.sheetnames[:2] == ['Revisão manual', 'Resultado resumo']
    ws = wb['Lançamentos']; head = [c.value for c in ws[1]]
    assert ws.cell(2, head.index('Resultado TOTVS (PT)') + 1).value == '✅ Lançado'
    assert ws.cell(2, head.index('Detalhe TOTVS (PT)') + 1).value == 'Seq 001, 11/28/2026, 4 dias → 12/01/2026'
    rv = list(wb['Revisão manual'].iter_rows(min_row=2, values_only=True))
    assert [r[0] for r in rv] == [3, 5]
    assert 'Sobrepõe' in rv[0][9] and 'RH' in rv[1][10]
    sm = list(wb['Resultado resumo'].iter_rows(values_only=True))
    assert sm[-1] == ('Total', 3, 1, 0, 1, 1, 0, 2)
    # 葡语界面不重复加葡语列
    out2, _ = core.writeback(xlsx, [t1, t2], 'pt', xlsx.with_name('pt.xlsx'))
    assert not any(str(c.value).endswith('(PT)') for c in openpyxl.load_workbook(out2)['Lançamentos'][1])


def test_summarize():
    res = {2: {'status': 'ok'}, 3: {'status': 'fail'}, 4: {'status': 'exists'}, 5: {'status': 'overlap'}}
    chk = {4: {'st': 'diff'}, 6: {'st': 'ok'}}
    assert core.summarize(res, chk) == {'ok': 1, 'exists': 1, 'overlap': 1, 'fail': 1, 'review': 3}
    assert core.summarize(res, chk, rows={2, 3}) == {'ok': 1, 'exists': 0, 'overlap': 0, 'fail': 1, 'review': 1}


G = Path(__file__).parent / 'golden'


@pytest.mark.parametrize('lang', ['zh', 'pt'])
def test_golden(tmp_path, lang):
    from tests.xlcmp import same
    out = tmp_path / 'out.xlsx'
    stats = task.writeback(G / 'afastamento_in.xlsx', [(G / 'afastamento_res.json').read_text(encoding='utf-8')], 'start', lang, out)
    assert same(out, G / f'afastamento_out_{lang}.xlsx') == []
    assert sum(stats.values()) == 6


def test_task_read_and_cmd():
    t = task.read(G / 'afastamento_in.xlsx')
    assert len(t) == 7 and t[0]['row'] == 2 and t[0]['key'] == '000101' and t[1]['key'] == '000101'
    assert task.cmd('start', [3, 4]) == 'window.__a.start({"rows": [3, 4]});'
    assert task.cmd('check') == 'window.__a.check({"all": true});'
    assert "'afast_results_w3'" in task.seed_js('{"results": {}}', '_w3')


@pytest.mark.parametrize('mjs', sorted((Path(__file__).parent / 'afastamento_js').glob('test_*.mjs')), ids=lambda p: p.stem)
def test_page_js(mjs):
    """原请假工具的 JS 测试（断言原样保留），跑在 公共函数 + 新 page.js 上。"""
    r = subprocess.run(['node', str(mjs)], capture_output=True, text=True, encoding='utf-8')
    assert r.returncode == 0, r.stderr + r.stdout


def test_progress_fin_in_browser():
    from tests.jsh import ev, open_page
    tab = open_page('common.html')
    try:
        ev(tab, "localStorage.clear(); localStorage.setItem('afast_results_w1', JSON.stringify({3: {r: 3, status: 'ok', det: 'x'}}))")
        ev(tab, task.script(task.read(G / 'afastamento_in.xlsx'), 'start', 'pt', '_w1'))
        p = ev(tab, 'window.__a.progress()')
        assert (p['n'], p['done'], p['fin'], p['running']) == (7, 1, [3], False)
        assert ev(tab, 'window.__a.ready()') is False
    finally:
        tab.close()
