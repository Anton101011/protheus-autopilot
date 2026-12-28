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
