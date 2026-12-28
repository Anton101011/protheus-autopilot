"""脱敏 · anonimização：发给 AI 之前把 CPF、工号、CID、姓名换成代号，回答回来在本机换回。映射只在内存里。"""
import re
import unicodedata

CPF = re.compile(r'(?<!\d)(\d{3}\.\d{3}\.\d{3}-\d{2}|\d{11})(?!\d)')
REG = re.compile(r'(?<![\d#])(\d{6})(?![\d])')
CID = re.compile(r'(?i)(\bCID\W{0,3})([A-Z]\d{2}(?:\.\d{1,2})?)\b')


def fold(s):
    return ''.join(c for c in unicodedata.normalize('NFKD', s.lower()) if not unicodedata.combining(c))


class Masker:
    def __init__(self, names=()):
        self.fwd, self.back = {}, {}
        self.names = sorted({n.strip() for n in names if n and len(n.strip()) > 3}, key=len, reverse=True)

    def code(self, kind, raw, canon=None):
        key = (kind, fold(raw) if kind == 'P' else raw)
        if key not in self.fwd:
            c = f'{kind}#{sum(1 for k in self.fwd if k[0] == kind) + 1}'
            self.fwd[key], self.back[c] = c, canon or raw
        return self.fwd[key]

    def mask(self, x):
        if isinstance(x, dict):
            return {k: (self.code('CID', str(v)) if k.lower() == 'cid' and v else self.mask(v)) for k, v in x.items()}
        if isinstance(x, (list, tuple)):
            return [self.mask(v) for v in x]
        if not isinstance(x, str):
            return x
        s = x
        for n in self.names:             # 姓名：不分大小写、不分重音
            pat = re.compile(r'(?<!\w)' + r'\s+'.join(map(re.escape, n.split())) + r'(?!\w)', re.I)
            s = pat.sub(lambda m: self.code('P', m[0], n), s)
            f = fold(n)
            if f != n.lower():
                pat = re.compile(r'(?<!\w)' + r'\s+'.join(map(re.escape, f.split())) + r'(?!\w)', re.I)
                s = ''.join(self._fold_sub(s, pat, n))
        s = CPF.sub(lambda m: self.code('CPF', m[0]), s)
        s = CID.sub(lambda m: m[1] + self.code('CID', m[2]), s)
        return REG.sub(lambda m: self.code('R', m[0]), s)

    def _fold_sub(self, s, pat, canon):
        """在去掉重音的文本上找姓名，替换原文里对应的那一段（长度不变）。"""
        f, i = fold(s), 0
        if len(f) != len(s):
            yield s
            return
        for m in pat.finditer(f):
            yield s[i:m.start()] + self.code('P', m[0], canon)
            i = m.end()
        yield s[i:]

    def unmask(self, s):
        return re.sub(r'\b(?:P|CPF|CID|R)#\d+\b', lambda m: self.back.get(m[0], m[0]), s) if isinstance(s, str) else s
