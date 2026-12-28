"""三语手册 · Manual trilíngue · Trilingual manual：manual/intro.<lang>.md + tasks/*/kb.<lang>.md → manual/out/manual_<lang>.html。
截图（docs/acceptance/img/*.png）直接嵌进 HTML，单个文件就能发给同事。用法：python manual/make.py [输出目录]"""
import base64
import html
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
IMG = ROOT / 'docs' / 'acceptance' / 'img'
ORDER = ['afastamento', 'dependentes', 'rescisao', 'transfer']
LANGS = {'zh': '中文', 'pt': 'Português', 'en': 'English'}
CSS = """body{font:15px/1.65 'Segoe UI','Microsoft YaHei UI',sans-serif;color:#0F172A;background:#F5F7FB;margin:0}
main{max-width:980px;margin:0 auto;padding:24px 32px 80px;background:#fff}nav.l{text-align:right}nav.l a{margin-left:12px}
h1{font-size:28px;border-bottom:3px solid #2563EB;padding-bottom:8px}h2{margin-top:44px;border-left:5px solid #2563EB;padding-left:10px}
h3{margin-top:26px;color:#1E3A8A}table{border-collapse:collapse;width:100%;margin:12px 0}th,td{border:1px solid #E6E9F0;padding:6px 9px;
text-align:left;vertical-align:top}td:first-child{min-width:5.5em}th{background:#EEF2FF}
code{background:#F1F5F9;padding:1px 5px;border-radius:4px}a{color:#2563EB}
img{max-width:100%;border:1px solid #E6E9F0;border-radius:6px;margin:10px 0}.toc{background:#F8FAFC;padding:10px 24px;border-radius:6px}"""


def inline(s):
    s = html.escape(s, quote=False)
    s = re.sub(r'`([^`]+)`', r'<code>\1</code>', s)
    return re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', s)


def image(alt, name):
    f = IMG / name
    if not f.exists():
        return ''     # 截图还没生成：先不放
    return f'<img alt="{html.escape(alt)}" src="data:image/png;base64,{base64.b64encode(f.read_bytes()).decode()}">'


def md(text, shift=0):
    """够用就好的 Markdown：标题、段落、列表、表格、粗体、代码、图片。shift = 标题往下降几级。"""
    out, para, lst, tbl = [], [], None, []

    def flush():
        nonlocal para, lst, tbl
        if para:
            out.append('<p>' + inline(' '.join(para)) + '</p>')
        if lst:
            out.append(f'<{lst[0]}>' + ''.join(f'<li>{inline(x)}</li>' for x in lst[1]) + f'</{lst[0]}>')
        if tbl:
            rows = [[c.strip() for c in r.strip().strip('|').split(' | ')] for r in tbl if not re.fullmatch(r'\|[-| ]+\|', r.strip())]
            out.append('<table><tr>' + ''.join(f'<th>{inline(c)}</th>' for c in rows[0]) + '</tr>' +
                       ''.join('<tr>' + ''.join(f'<td>{inline(c)}</td>' for c in r) + '</tr>' for r in rows[1:]) + '</table>')
        para, lst, tbl = [], None, []
    for line in text.splitlines():
        s = line.strip()
        m = re.match(r'(#+) (.*)', s)
        if not s:
            flush()
        elif m:
            flush()
            n = min(len(m.group(1)) + shift, 4)
            out.append(f'<h{n} id="s{len(out)}_{shift}">{inline(m.group(2))}</h{n}>')
        elif im := re.fullmatch(r'!\[(.*)\]\((.*)\)', s):
            flush()
            out.append(image(*im.groups()))
        elif s.startswith('|'):
            if para or lst:
                flush()
            tbl.append(s)
        elif lm := re.match(r'(\d+\.|-) (.*)', s):
            if para or tbl:
                flush()
            kind = 'ol' if lm.group(1)[0].isdigit() else 'ul'
            if lst and lst[0] != kind:
                flush()
            lst = lst or (kind, [])
            lst[1].append(lm.group(2))
        else:
            if lst or tbl:
                flush()
            para.append(s)
    flush()
    return '\n'.join(out)


def build(lang):
    body = md((ROOT / 'manual' / f'intro.{lang}.md').read_text(encoding='utf-8'))
    body += ''.join('\n' + md((ROOT / 'tasks' / t / f'kb.{lang}.md').read_text(encoding='utf-8'), shift=1) for t in ORDER)
    toc = ''.join(f'<li><a href="#{i}">{t}</a></li>' for i, t in re.findall(r'<h2 id="([^"]+)">(.*?)</h2>', body))
    title = re.search(r'<h1[^>]*>(.*?)</h1>', body).group(1)
    links = ''.join(f'<a href="manual_{k}.html">{v}</a>' for k, v in LANGS.items() if k != lang)
    return (f'<!DOCTYPE html><html lang="{lang}"><head><meta charset="utf-8"><title>{re.sub("<[^>]+>", "", title)}</title>'
            f'<style>{CSS}</style></head><body><main><nav class="l">{links}</nav>'
            + body.replace('</h1>', f'</h1><div class="toc"><ol>{toc}</ol></div>', 1) + '</main></body></html>')


if __name__ == '__main__':
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / 'manual' / 'out'
    out.mkdir(parents=True, exist_ok=True)
    for lang in LANGS:
        (out / f'manual_{lang}.html').write_text(build(lang), encoding='utf-8', newline='\n')
    print('manual →', out)
