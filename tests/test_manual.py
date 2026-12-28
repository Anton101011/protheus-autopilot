"""三语手册：三个文件都生成；界面上的状态 / 按钮 / 模式名称都在本语言手册里；不含主机地址和 11 位数字。"""
import json
import re
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope='module')
def out(tmp_path_factory):
    d = tmp_path_factory.mktemp('manual')
    r = subprocess.run([sys.executable, str(ROOT / 'manual' / 'make.py'), str(d)], capture_output=True, text=True, encoding='utf-8',
                       env={**os.environ, 'PYTHONIOENCODING': 'utf-8'})
    assert r.returncode == 0, r.stderr
    return d


@pytest.mark.parametrize('lang', ['zh', 'pt', 'en'])
def test_labels_in_manual(out, lang):
    from tasks import ALL
    html = (out / f'manual_{lang}.html').read_text(encoding='utf-8')
    plain = re.sub(r'<[^>]+>', '', html).replace('&amp;', '&')
    tx = (ROOT / 'ui' / 'i18n.js').read_text(encoding='utf-8')
    tx = json.loads(tx[tx.index('{'):tx.rindex('}') + 1])
    want = [v[('zh', 'pt', 'en').index(lang)].split('{')[0].split('·')[0].split('（')[0].split(' (')[0].strip(' ▶')
            for k, v in tx.items() if k.startswith(('st_', 'b_', 'm_')) and k not in ('m_copy', 'm_paste', 'm_log', 'm_general', 'm_dashboard')]
    want += [t.NAME[lang] for t in ALL]
    miss = [w for w in want if w and w not in plain]
    assert not miss, miss
    assert '<h2' in html and all(f'manual_{x}.html' in html for x in ('zh', 'pt', 'en') if x != lang)


def test_no_secrets(out):
    for f in out.glob('*.html'):
        s = f.read_text(encoding='utf-8')
        assert ('cloud' + 'totvs') not in s.lower()
        assert not re.search(r'(?<!\d)\d{11}(?!\d)', re.sub(r'data:image/[^"]+', '', s))


def test_kb_per_language():
    for t in ('afastamento', 'dependentes', 'rescisao', 'transfer'):
        assert all((ROOT / 'tasks' / t / f'kb.{lang}.md').exists() for lang in ('zh', 'pt', 'en')), t
