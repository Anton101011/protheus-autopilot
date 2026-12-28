"""AI 助手：知识库切片 + 本地 BM25 检索 + 行明细 → 问所选服务商（Anthropic SDK / OpenAI 兼容接口）。key 用 Windows DPAPI 加密存本机。"""
import base64
import ctypes
import json
import math
import re
import sys
import unicodedata
import urllib.error
import urllib.request
from ctypes import wintypes
from pathlib import Path

ROOT = Path(getattr(sys, '_MEIPASS', Path(__file__).resolve().parents[1]))
KB = ROOT / 'tasks'   # 每个流程一份 tasks/<id>/kb.md（中 / 英 / 葡）


def docs(tid=None):
    """知识库 = 手册：通用部分 + 当前流程（没选流程时：全部流程），三种语言都放进去。→ [(来源名, 文本)]"""
    fs = sorted((ROOT / 'manual').glob('intro.*.md')) + sorted(KB.glob(f"{tid or '*'}/kb.*.md"))
    return [(f.parent.name if f.parent.name != 'manual' else 'manual', f.read_text(encoding='utf-8')) for f in fs]


def kb_text(tid=None):
    return '\n\n'.join(t for _, t in docs(tid))


# 名字 → (接口, base URL, 默认模型)；模型名在设置里可改
PROVIDERS = {
    'Anthropic (Claude)': ('anthropic', '', 'claude-opus-5-5'),
    'OpenAI': ('openai', 'https://api.openai.com/v1', 'gpt-5'),
    'DeepSeek': ('openai', 'https://api.deepseek.com/v1', 'deepseek-chat'),
    '通义千问 Qwen': ('openai', 'https://dashscope.aliyuncs.com/compatible-mode/v1', 'qwen-plus'),
    'Kimi (Moonshot)': ('openai', 'https://api.moonshot.cn/v1', 'kimi-latest'),
    '智谱 GLM': ('openai', 'https://open.bigmodel.cn/api/paas/v4', 'glm-4-plus'),
    'Google Gemini': ('openai', 'https://generativelanguage.googleapis.com/v1beta/openai', 'gemini-2.5-flash'),
    'OpenAI 兼容（自定义）': ('openai', '', ''),
}
STOP = set('的了吗呢吧啊么怎办什为何这那是在我你他请能会要')
ZSTOP = {'今天', '昨天', '明天', '现在', '一下'}   # 太常见的中文词：不能当成「问的是这个工具」的证据
LSTOP = set('a an the of to in on at is are be do does did i me my we you it this that what why how when which who for with and or not can will '
            'about write tell give o os as um uma de da do das dos em no na e é que por para com se eu me qual quando como onde porque'.split())   # 虚词：不参与检索
LANG_NAME = {'zh': '简体中文', 'en': 'English', 'pt': 'português do Brasil'}


class AIError(Exception):
    pass


# ---------- 切片 + 检索 ----------
def chunks(text, size=800):
    """切片：先按 ## / ### 标题，再按空行分段；段落太长再按句子（。！？；.!?;）切；每片 ≤ size 字，都带上标题。"""
    out = []
    for sec in re.split(r'\n(?=###? )', text):
        head = sec.split('\n', 1)[0] if sec.startswith('##') else ''
        cur = ''
        for para in re.split(r'\n\s*\n', sec):
            for piece in _sentences(para, size - len(head) - 2):
                if cur and len(cur) + len(piece) + 1 > size:
                    out.append(cur.strip())
                    cur = head + '\n' if head and not piece.startswith(head) else ''
                cur += piece + ('\n' if piece is not None else '')
        if cur.strip():
            out.append(cur.strip())
    return out


def _sentences(para, size):
    if len(para) <= size:
        return [para]
    out, cur = [], ''
    for sn in re.split(r'(?<=[。！？；.!?;])\s*', para):
        for i in range(0, max(1, len(sn)), size):           # 一句本身太长：硬切
            part = sn[i:i + size]
            if cur and len(cur) + len(part) > size:
                out.append(cur)
                cur = ''
            cur += part
    return out + [cur] if cur else out


def tokens(s):
    """拉丁词：小写去重音、取前 6 字母（sobreposto ≈ sobreposição）；中文：二元组（单字太常见，会把「怎么办」这类虚词算进去）。"""
    s = unicodedata.normalize('NFKD', s.lower())
    s = ''.join(c for c in s if not unicodedata.combining(c))
    out = [w[:6] for w in re.findall(r'[a-z0-9]+(?:\.[0-9]+)?', s)]
    for run in re.findall(r'[一-鿿]+', s):
        out += [g for g in (run[i:i + 2] for i in range(len(run) - 1)) if not set(g) & STOP and g not in ZSTOP] or [run]
    return out


class Index:
    """BM25（k1=1.5, b=0.75）。"""
    def __init__(self, docs):
        self.docs = docs
        self.tf = [{} for _ in docs]
        for d, tf in zip(docs, self.tf):
            for t in tokens(d):
                tf[t] = tf.get(t, 0) + 1
        self.len = [sum(tf.values()) for tf in self.tf]
        self.avg = sum(self.len) / max(1, len(docs))
        df = {}
        for tf in self.tf:
            for t in tf:
                df[t] = df.get(t, 0) + 1
        self.idf = {t: math.log(1 + (len(docs) - n + 0.5) / (n + 0.5)) for t, n in df.items()}

    def scores(self, q):
        qt = set(tokens(q)) - LSTOP
        return [sum(self.idf.get(t, 0) * tf[t] * 2.5 / (tf[t] + 1.5 * (0.25 + 0.75 * n / self.avg)) for t in qt if t in tf)
                for tf, n in zip(self.tf, self.len)]

    def rank(self, q, k=4):
        sc = self.scores(q)
        return [i for i in sorted(range(len(self.docs)), key=lambda i: -sc[i])[:k] if sc[i] > 0]

    def best(self, q):
        return max(self.scores(q), default=0)

    def search(self, q, k=4):
        return [self.docs[i] for i in self.rank(q, k)]


def row_context(q, res, data):
    """问句里提到的行号（第 N 行 / row N / linha N）、6 位工号或姓名 → 那几行的 Excel 内容 + 结果。"""
    rows = {int(x) for x in re.findall(r'(?:第\s*|row\s*|linha\s*|行\s*)(\d{1,5})', q, re.I)}
    regs, up = set(re.findall(r'\b(\d{6})\b', q)), q.upper()
    name = lambda d: str(d.get('name') or d.get('nome') or '')  # noqa: E731
    hit = [d for d in data if d['row'] in rows or d.get('reg') in regs or (len(name(d)) > 8 and name(d)[:20].upper() in up)][:10]
    return '\n'.join(json.dumps({'excel': {k: v for k, v in d.items() if k != 'key'}, 'result': res.get(d['row'])}, ensure_ascii=False) for d in hit)


NAMES = {'manual': '手册 · Manual', 'afastamento': '请假录入 · Afastamentos', 'dependentes': '家属导入 · Dependentes',
         'rescisao': '离职勾选 · Rescisões', 'transfer': '批量调动 · Transferências'}
VIEWQ = re.compile(r'这页|此页|页面|看板|总结|汇总|本月|这个月|本周|多少|统计|趋势|this page|dashboard|summar|how many|total|trend|'
                   r'esta p[aá]gina|painel|resum|quant|tend', re.I)
MIN = 2.5     # 检索最高分低于这个 = 和手册无关（标准问答集里调出来的）


class Brain:
    """一次提问的知识：整本手册（按片编号 [K#]）+ 页面 / 行数据（[D#]）。数字只来自数据，不让 AI 算。"""
    def __init__(self, tid=None):
        self.secs = []
        for src, text in docs(tid):
            for c in chunks(text):
                self.secs.append({'id': f'K{len(self.secs) + 1}', 'title': f"{NAMES.get(src, src)} · {c.split(chr(10))[0].strip('# ')}", 'text': c,
                                  'own': src == tid})
        self.idx = Index([(s['text'].split('\n')[0] + '\n') * 2 + s['text'] for s in self.secs])   # 标题算三遍：问到标题的那节排前面

    def gate(self, q, view=None, rows=''):
        """问题和手册、数据都对不上 → False：不调用 AI，直接说不知道。"""
        return bool(rows) or bool(view and VIEWQ.search(q)) or self.idx.best(q) >= MIN

    def context(self, q, view=None, rows=''):
        sc = [x * (1.5 if s['own'] else 1) for x, s in zip(self.idx.scores(q), self.secs)]     # 当前流程的说明优先
        hit = [i for i in sorted(range(len(sc)), key=lambda i: -sc[i])[:4] if sc[i] > 0]
        data = [x for x in (json.dumps(view, ensure_ascii=False) if view else '', rows) if x]
        ctx = '\n\n'.join(f"[{s['id']}] {s['text']}" for s in self.secs) + ''.join(f'\n\n[D{i}] {d}' for i, d in enumerate(data, 1))
        return ctx, [self.secs[i] for i in hit]


def system_prompt(lang, extra=''):
    return (f'You are the in-app support assistant of "Protheus Autopilot", a desktop tool that runs four TOTVS Protheus batch flows from Excel: '
            f'leave records (Leave File), dependants import + maintenance (Dependants), termination ticking (Supplemental Termination in Batches) and '
            f'batch transfers (Transfers). Answer in {LANG_NAME[lang]}, briefly and concretely (steps, not essays). Use only the manual excerpts [K#] '
            f'and the data blocks [D#] given with the question, and cite them like [K3] or [D1] after each statement; if they do not cover it, say so '
            f'and suggest asking HR or the tool owner. Copy numbers exactly from [D#]; never compute or estimate new numbers. Codes like P#1, R#2, '
            f'CPF#3, CID#1 are anonymised people / registrations / CPFs / CIDs: use them as they are. '
            f'Never invent Protheus screens or data, and never advise changing sensitive cases (disability, unknown kinship, '
            f'transfers, branch mismatch) or clicking Calculate / Confirm without a human check.' + (f'\n\n{extra}' if extra else ''))


def ask(cfg, question, context, lang, history=(), system=None):
    """cfg = {'provider', 'base_url', 'model', 'key'}；history = [(问, 答)…]。返回回答文本，出错抛 AIError（带可读原因）。"""
    kind, base, model = PROVIDERS.get(cfg.get('provider'), PROVIDERS['OpenAI 兼容（自定义）'])
    base, model, key = cfg.get('base_url') or base, cfg.get('model') or model, cfg.get('key') or ''
    if not key or not model:
        raise AIError('no API key / model — ⚙')
    msgs = [m for q, a in history for m in ({'role': 'user', 'content': q}, {'role': 'assistant', 'content': a})]
    msgs.append({'role': 'user', 'content': f'<context>\n{context}\n</context>\n\n{question}'})
    return (_anthropic if kind == 'anthropic' else _openai)(base, model, key, system or system_prompt(lang), msgs)


def _anthropic(base, model, key, system, msgs):
    import anthropic
    client = anthropic.Anthropic(api_key=key, base_url=base or None, timeout=120, max_retries=2)
    try:
        r = client.beta.messages.create(model=model, max_tokens=16000, system=system, messages=msgs,
                                        betas=['server-side-fallback-2026-07-01'], fallbacks='default')   # 拒答时服务端自动换模型
    except anthropic.AuthenticationError:
        raise AIError('API key invalid (401)')
    except anthropic.PermissionDeniedError:
        raise AIError('API key has no permission (403)')
    except anthropic.NotFoundError:
        raise AIError(f'model "{model}" not found (404)')
    except anthropic.RateLimitError:
        raise AIError('rate limited (429), try again later')
    except anthropic.APIStatusError as e:
        raise AIError(f'HTTP {e.status_code}: {e.message}')
    except anthropic.APIConnectionError as e:
        raise AIError(f'network error: {e}')
    if r.stop_reason == 'refusal':
        raise AIError('the model declined to answer')
    return ''.join(b.text for b in r.content if b.type == 'text').strip()


def _openai(base, model, key, system, msgs):
    if not base:
        raise AIError('base URL missing — ⚙')
    body = json.dumps({'model': model, 'messages': [{'role': 'system', 'content': system}] + msgs}).encode()
    req = urllib.request.Request(base.rstrip('/') + '/chat/completions', body, {'Content-Type': 'application/json', 'Authorization': f'Bearer {key}'})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return json.loads(r.read())['choices'][0]['message']['content'].strip()
    except urllib.error.HTTPError as e:
        try:
            msg = json.loads(e.read()).get('error', {}).get('message', '')
        except Exception:
            msg = ''
        raise AIError(f'HTTP {e.code}: {msg}'.strip(': '))
    except (urllib.error.URLError, OSError, KeyError, ValueError) as e:
        raise AIError(f'network error: {e}')


# ---------- key 加密（Windows DPAPI：只有这个 Windows 用户能解开） ----------
class _Blob(ctypes.Structure):
    _fields_ = [('n', wintypes.DWORD), ('p', ctypes.POINTER(ctypes.c_char))]


def _dpapi(data, protect):
    src, out = _Blob(len(data), ctypes.cast(ctypes.create_string_buffer(data, len(data)), ctypes.POINTER(ctypes.c_char))), _Blob()
    fn = ctypes.windll.crypt32.CryptProtectData if protect else ctypes.windll.crypt32.CryptUnprotectData
    if not fn(ctypes.byref(src), None, None, None, None, 0, ctypes.byref(out)):
        raise AIError('DPAPI failed')
    try:
        return ctypes.string_at(out.p, out.n)
    finally:
        ctypes.windll.kernel32.LocalFree(out.p)


def protect(s):
    return base64.b64encode(_dpapi(s.encode(), True)).decode() if s else ''


def unprotect(s):
    try:
        return _dpapi(base64.b64decode(s), False).decode() if s else ''
    except Exception:
        return ''
