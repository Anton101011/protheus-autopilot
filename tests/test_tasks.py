"""插件约定：按表头认流程、写回时目标文件被占用要报错。"""
import msvcrt
import sys
from pathlib import Path

import openpyxl
import pytest

import tasks
from engine import xl

HEADS = {
    'afastamento': ('Lançamentos', ['Lote', 'Matrícula', 'Colaborador', 'Código Ausência', 'Data Afastamento', 'Dias', 'Data Fim', 'CID',
                                    'Status']),
    'dependentes': ('Planilha1', ['SRA', 'Filial', 'Data Admissão']),
    'rescisao': ('Plan1', ['Filial', 'Matricula', 'Nome']),
    'transfer': ('Sheet', ['Matricula', 'CPF', 'Nome do funcionário', 'Filial PARA', 'Centro de custo PARA']),
}


def make(tmp_path, sheet, head, name='x.xlsx'):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = sheet
    ws.append(head)
    ws.append(['1'] * len(head))
    p = tmp_path / name
    wb.save(p)
    return p


@pytest.mark.parametrize('tid', list(HEADS))
def test_detect_each(tmp_path, tid):
    assert tasks.detect(make(tmp_path, *HEADS[tid])).ID == tid


def test_detect_none(tmp_path):
    assert tasks.detect(make(tmp_path, 'S', ['foo', 'bar'])) is None


def test_all_order():
    assert [t.ID for t in tasks.ALL] == ['afastamento', 'dependentes', 'rescisao', 'transfer']
    assert all(set(t.NAME) == {'zh', 'pt', 'en'} for t in tasks.ALL)


def test_writeback_locked(tmp_path):
    src = make(tmp_path, *HEADS['rescisao'])
    out = tmp_path / 'out.xlsx'
    out.write_bytes(src.read_bytes())
    with open(out, 'r+b') as f:
        msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        with pytest.raises(PermissionError):
            xl.save_copy(src, out, lambda wb: None)
        f.seek(0)
        msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)


def test_transfer_templates_found_in_exe_layout(monkeypatch):
    """exe 里 sys._MEIPASS = 解压目录，结构和仓库根目录一样（tasks/transfer/*.js）。"""
    import importlib
    from tasks.transfer import core
    monkeypatch.setattr(sys, '_MEIPASS', str(Path(__file__).resolve().parents[1]), raising=False)
    try:
        assert 'function' in importlib.reload(core)._t('run.js')
    finally:
        monkeypatch.undo()
        importlib.reload(core)
