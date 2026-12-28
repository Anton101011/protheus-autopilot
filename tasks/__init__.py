"""流程插件 · plugins de fluxo：每个流程一个子目录（task.py + page.js + kb.<lang>.md）。"""
import sys
from pathlib import Path

ROOT = Path(getattr(sys, '_MEIPASS', Path(__file__).resolve().parents[1]))
COMMON = ROOT / 'web' / 'common.js'


def bundle_js(body, lang='zh', ns='', **ph):
    """公共函数 + 流程脚本 → 一个 IIFE；替换占位符（语言、命名空间、其他 /*__X__*/ 占位）。"""
    js = '(() => {\n' + COMMON.read_text(encoding='utf-8') + body + '\n})();\n'
    js = js.replace("'/*__LANG__*/zh'", repr(lang)).replace("'/*__NS__*/'", repr(ns))
    for k, v in ph.items():
        js = js.replace(k, v)
    return js


def _norm(s):
    import unicodedata
    s = unicodedata.normalize('NFKD', str(s or '')).encode('ascii', 'ignore').decode()
    return ' '.join(s.lower().split())


def sheets_of(xlsx):
    """{工作表名: 第一行表头（规范化：小写、去重音）}"""
    import openpyxl
    wb = openpyxl.load_workbook(xlsx, read_only=True, data_only=True)
    try:
        return {ws.title: [_norm(c) for c in next(ws.iter_rows(max_row=1, values_only=True), ())] for ws in wb.worksheets}
    finally:
        wb.close()


def detect(xlsx):
    """认出这个 Excel 属于哪个流程；认不出或多个都像时返回 None。"""
    sh = sheets_of(xlsx)
    hit = [t for t in ALL if t.match(sh)]
    return hit[0] if len(hit) == 1 else None


def tier(task, status):
    """结果分三档（卡片 / 合计的 ✅ ⚠ ❌）。"""
    return 'ok' if status in task.TIER['ok'] else 'mid' if status in task.TIER['mid'] else 'bad'


from tasks.afastamento import task as afastamento  # noqa: E402
from tasks.dependentes import task as dependentes  # noqa: E402
from tasks.rescisao import task as rescisao  # noqa: E402
from tasks.transfer import task as transfer  # noqa: E402

ALL = [afastamento, dependentes, rescisao, transfer]
