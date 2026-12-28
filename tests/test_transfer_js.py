"""批量调动原有的 jsdom 测试（tests/transfer/js，node --test），全部要通过。"""
import shutil
import subprocess
from pathlib import Path

import pytest

JS = Path(__file__).parent / 'transfer' / 'js'


@pytest.mark.skipif(not shutil.which('node'), reason='no node')
def test_transfer_js_suite():
    if not (JS / 'node_modules').exists():
        subprocess.run('npm ci --silent', cwd=JS, shell=True, check=True)
    r = subprocess.run('node --test', cwd=JS, shell=True, capture_output=True, text=True, encoding='utf-8')
    assert r.returncode == 0 and '# fail 0' in r.stdout.replace('ℹ', '#'), r.stdout[-2000:]
