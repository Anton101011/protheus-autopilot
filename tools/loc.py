"""代码量统计。
  python tools/loc.py        v1 口径：仓库里 .py/.pyw/.js，不含 tests/ docs/ manual/out/，对比 4 个旧工具
  python tools/loc.py --v2   v2 口径（v2 设计 §8）：重写的界面和调度部分 对比 v1 的 2,038 行（目标 ≤ 50%）；新功能单独列"""
import ast
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = {'lines': 7171, 'chars': 298809}   # 4 个旧工具同口径（设计 §8）
SKIP = ('tests/', 'docs/', 'manual/out/', 'build/', 'dist/', 'ui/vendor/')
V1_REWRITTEN = 2038   # v1：app.pyw ui/transfer_page.py engine/texts.py runner.py queue.py cdp.py xl.py tasks/__init__.py build_exe.py make_icon.py manual/make.py
REWRITE = ['app.py', 'engine/runner.py', 'engine/queue.py', 'engine/cdp.py', 'engine/xl.py', 'engine/jobs.py', 'engine/transfer_job.py', 'tasks/__init__.py',
           'build_exe.py', 'make_icon.py', 'manual/make.py', 'ui/index.html', 'ui/app.css', 'ui/app.js', 'ui/i18n.js']
NEW = ['engine/history.py', 'engine/mask.py', 'ui/views.js']
API_NEW = {'dashboard', 'history_q', 'export', 'snapshot', 'prompts', 'prompt_modules', 'masker', 'rows_for', 'ask', 'clipboard'}   # api.py 里的新功能方法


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


def lines(f):
    return (ROOT / f).read_text(encoding='utf-8').splitlines()


def v2():
    """返回 (重写部分 {文件: 行数}, 新功能 {文件: 行数}, 超长行)。api.py 按方法拆：新功能方法算新功能，其余算重写部分。"""
    api = lines('engine/api.py')
    tree = ast.parse('\n'.join(api))
    cls = next(n for n in tree.body if isinstance(n, ast.ClassDef))
    new_api = sum(n.end_lineno - n.lineno + 1 + bool(n.decorator_list) for n in cls.body if isinstance(n, ast.FunctionDef) and n.name in API_NEW)
    rw = {f: len(lines(f)) for f in REWRITE if (ROOT / f).exists()}
    rw['engine/api.py (其余)'] = len(api) - new_api
    nw = {f: len(lines(f)) for f in NEW}
    nw['engine/api.py (新功能方法)'] = new_api
    long_ = [f'{f}:{i}' for f in [*REWRITE, *NEW, 'engine/api.py'] if (ROOT / f).exists() for i, s in enumerate(lines(f), 1) if len(s) > 160]
    return rw, nw, long_


if __name__ == '__main__' and '--v2' in sys.argv:
    rw, nw, long_ = v2()
    for f, n in rw.items():
        print(f'{n:6} {f}')
    print(f'{sum(rw.values()):6} 重写的界面和调度部分 = {sum(rw.values()) / V1_REWRITTEN:.0%} of v1 {V1_REWRITTEN}（目标 ≤ 50% = {V1_REWRITTEN // 2}）')
    for f, n in nw.items():
        print(f'{n:6} {f}')
    print(f'{sum(nw.values()):6} 新功能（单独统计）')
    print(f'{len(long_)} lines > 160 chars' + (': ' + ', '.join(long_[:30]) if long_ else ''))
elif __name__ == '__main__':
    total, per, long_, chars = count()
    for f, n in sorted(per.items()):
        print(f'{n:6} {f}')
    print(f'{total:6} lines = {total / BASE["lines"]:.0%} of baseline {BASE["lines"]} (target <= 70%)')
    print(f'{chars:6} chars = {chars / BASE["chars"]:.0%} of baseline {BASE["chars"]} (target <= 70%)')
    print(f'{len(long_)} lines > 160 chars' + (': ' + ', '.join(long_[:20]) if long_ else ''))
