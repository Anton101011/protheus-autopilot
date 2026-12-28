"""防泄露检查：真实数据、网址、像 CPF 的数字不许进仓库。pre-commit 和测试都跑。
python tools/guard.py        检查暂存区；  python tools/guard.py --all   检查全部已跟踪文件"""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_OK = ('tests/golden/', 'tests/data/')
BAD_NAME = re.compile(r'(\.xlsx?|\.csv)$|(^|/)default_url\.txt$|(^|/)session\.json$', re.I)
BAD_TEXT = [(re.compile(b'cloud' + b'totvs', re.I), 'Protheus host'), (re.compile(rb'(?<!\d)\d{11}(?!\d)'), 'CPF-like number'),
            (re.compile(rb'[A-Za-z]:[\\/]+Users[\\/]+(?!<you>|colega[\\/])[\w.-]+', re.I), 'Windows user folder')]


def scan(paths, root=ROOT):
    out = []
    for p in map(Path, paths):
        rel = p.resolve().relative_to(Path(root).resolve()).as_posix()
        if BAD_NAME.search(rel) and not rel.startswith(DATA_OK):
            out.append(f'{rel}: data/secret file')
            continue
        if not p.is_file() or rel.startswith(DATA_OK) or p.suffix in ('.png', '.ico', '.exe'):
            continue
        body = p.read_bytes()
        for re_, why in BAD_TEXT:
            if re_.search(body) and not (why == 'CPF-like number' and rel.startswith('tests/')):
                out.append(f'{rel}: {why}')
    return out


def main():
    cmd = ['git', 'ls-files'] if '--all' in sys.argv else ['git', 'diff', '--cached', '--name-only', '--diff-filter=ACM']
    files = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True).stdout.split()
    bad = scan([ROOT / f for f in files])
    print('\n'.join(bad) or 'guard: clean')
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
