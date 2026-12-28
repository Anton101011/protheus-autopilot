"""AI 标准问答集（离线，必须 100% 通过）：出处要包含标准答案那一节；无关问题被拦下、不调用 AI；页面 / 行数据进上下文并带 [D#] 编号；切句。"""
import json
from pathlib import Path

import pytest

from engine import ai

GOLD = json.loads((Path(__file__).with_name('ai_golden.json')).read_text(encoding='utf-8'))


@pytest.mark.parametrize('g', GOLD, ids=[g['q'][:30] for g in GOLD])
def test_golden(g):
    b = ai.Brain(g['task'])
    view, rows = g.get('view'), g.get('rows', '')
    ok = b.gate(g['q'], view, rows)
    if g.get('blocked'):
        assert not ok
        return
    assert ok
    ctx, src = b.context(g['q'], view, rows)
    if 'expect' in g:
        want = g['expect'] if isinstance(g['expect'], list) else [g['expect']]      # 几节都能回答时，列出每一节
        assert any(w.lower() in s['title'].lower() for s in src for w in want), [s['title'] for s in src]
    if 'fact' in g:
        assert g['fact'] in ctx and '[D1]' in ctx


def test_whole_manual_in_context():
    b = ai.Brain('dependentes')
    ctx, _ = b.context('F11', None, '')
    assert all(f'[K{i}]' in ctx for i in range(1, len(b.secs) + 1))


def test_sentence_split():
    long = '## T\n' + '。'.join(['这是一句很长的话' * 8] * 20) + '。'
    cs = ai.chunks(long, 300)
    assert len(cs) > 3 and all(len(c) <= 300 for c in cs) and all(c.startswith('## T') for c in cs)
    assert all(c.rstrip().endswith('。') for c in cs[:-1])


def test_module_prompt_goes_into_system():
    s = ai.system_prompt('zh', 'EXTRA RULE 42')
    assert 'EXTRA RULE 42' in s and '[K' in s and '中文' in s
