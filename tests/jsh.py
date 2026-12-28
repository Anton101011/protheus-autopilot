"""测试工具：无界面 Chrome/Edge 打开本地假页面，注入脚本，执行 JS，截图。"""
import base64
import tempfile
from pathlib import Path

import pytest

from engine import cdp

PAGES = Path(__file__).parent / 'pages'


def browser():
    exe = next(iter(cdp.find_browsers().values()), None)
    if not exe:
        pytest.skip('no Chrome/Edge')
    return exe


def open_page(name):
    t = cdp.Tab.launch(browser(), cdp.free_port(), tempfile.mkdtemp(), (PAGES / name).as_uri(), headless=True)
    t.focus_emulation()
    return t


def ev(tab, js, wait=False, timeout=60):
    return tab.eval(js, await_promise=wait, timeout=timeout)


def shot(tab, path):
    data = tab.send('Page.captureScreenshot', format='png')['data']
    Path(path).write_bytes(base64.b64decode(data))
    return path
