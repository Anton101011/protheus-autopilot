"""代码量统计（设计 §8）：仓库里 .py/.pyw/.js，不含 tests/ docs/ manual/out/。目标 ≤ 5000 行，每行 ≤ 160 字符。"""
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = {'lines': 7171, 'chars': 298809}   # 4 个旧工具同口径（设计 §8）
SKIP = ('tests/', 'docs/', 'manual/out/', 'build/', 'dist/')


def count(root=ROOT):
    files = subprocess.run(['git', 'ls-files', '-co', '--exclude-standard'], cwd=root, capture_output=True, text=True).stdout.split()
    per, long_, chars = {}, [], 0
    for f in files:
        if f.endswith(('.py', '.pyw', '.js')) and not f.startswith(SKIP):
            lines = (Path(root) / f).read_text(encoding='utf-8').splitlines()
            per[f] = len(lines)
            chars += sum(len(''.join(x.split())) for x in lines)
            long_ += [f'{f}:{i}' for i, s in enumerate(lines, 1) if len(s) > 160]
    return sum(per.values()), per, long_, chars


if __name__ == '__main__':
    total, per, long_, chars = count()
    for f, n in sorted(per.items()):
        print(f'{n:6} {f}')
    print(f'{total:6} lines = {total / BASE["lines"]:.0%} of baseline {BASE["lines"]} (target <= 70%)')
    print(f'{chars:6} chars = {chars / BASE["chars"]:.0%} of baseline {BASE["chars"]} (target <= 70%)')
    print(f'{len(long_)} lines > 160 chars' + (': ' + ', '.join(long_[:20]) if long_ else ''))
