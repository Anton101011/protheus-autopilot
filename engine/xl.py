"""Excel 公共函数 · funções de Excel：写回一律写到副本，原文件不动。"""
import shutil
from functools import lru_cache

import openpyxl
from openpyxl.styles import Font, PatternFill

BOLD = Font(bold=True)


@lru_cache(None)
def fill(hex_):
    return PatternFill('solid', start_color=hex_, end_color=hex_)


def head(ws, row, titles, start=1):
    for i, t in enumerate(titles):
        c = ws.cell(row, start + i, t)
        c.font = BOLD


def save_copy(src, out, fn):
    """复制 src → out，fn(wb) 改内容，保存。目标文件被 Excel 打开时抛 PermissionError（调用方稍后重试）。"""
    if str(src) != str(out):
        shutil.copyfile(src, out)
    wb = openpyxl.load_workbook(out)
    r = fn(wb)
    wb.save(out)
    return r
