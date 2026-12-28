r"""打包 · Gerar executável · Build：python build_exe.py → dist\ProtheusAutopilot.exe
先生成三语手册（manual/make.py）和图标（make_icon.py）。default_url.txt 存在才带进 exe（这个文件不进仓库）。
python build_exe.py --public → 不带登录网址，给 GitHub Release 用（第一次打开浏览器后自己输入网址，工具会记住）。"""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent

if __name__ == '__main__':
    for s in ('manual/make.py', 'make_icon.py'):
        subprocess.run([sys.executable, str(HERE / s)], cwd=HERE, check=True)
    data = [('web', 'web'), ('ui', 'ui'), ('engine/prompts.json', 'engine'), ('tasks', 'tasks'), ('manual', 'manual'), ('icon.ico', '.'), ('icon.png', '.')]
    data += [('default_url.txt', '.')] if (HERE / 'default_url.txt').exists() and '--public' not in sys.argv else []
    subprocess.run([sys.executable, '-m', 'PyInstaller', '--noconfirm', '--onefile', '--windowed', '--name', 'ProtheusAutopilot',
                    '--icon', str(HERE / 'icon.ico'), '--splash', str(HERE / 'splash.png'),
                    *[a for src, dst in data for a in ('--add-data', f'{HERE / src};{dst}')],
                    '--exclude-module', 'pytest', '--collect-all', 'webview', '--collect-submodules', 'anthropic', str(HERE / 'app.py')],
                   cwd=HERE, check=True)
    print(HERE / 'dist' / 'ProtheusAutopilot.exe')
