import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import guard  # noqa: E402


def test_flags_data_and_secrets(tmp_path):
    (tmp_path / 'x.xlsx').write_bytes(b'x')
    (tmp_path / 'default_url.txt').write_text('u')
    (tmp_path / 'a.py').write_text('URL = "https://je1.protheus.' + 'cloud' + 'totvs.com.br"')
    (tmp_path / 'b.js').write_text('const cpf = "12345678901";')
    bad = guard.scan([str(tmp_path / f) for f in ('x.xlsx', 'default_url.txt', 'a.py', 'b.js')], root=tmp_path)
    assert len(bad) == 4



def test_flags_windows_user_folder(tmp_path):
    (tmp_path / 'p.md').write_text('repo at C:\\' + 'Users\\some.body\\proj')
    (tmp_path / 'q.py').write_text("HOME = 'C:/" + "Users/Ana/Desktop'")
    (tmp_path / 'ok.md').write_text('%USERPROFILE%\\proj  C:\\' + 'Users\\<you>  C:\\' + 'Users\\colega\\Desktop')
    bad = guard.scan([str(tmp_path / f) for f in ('p.md', 'q.py', 'ok.md')], root=tmp_path)
    assert bad == ['p.md: Windows user folder', 'q.py: Windows user folder']

def test_allows_golden(tmp_path):
    g = tmp_path / 'tests' / 'golden'
    g.mkdir(parents=True)
    (g / 'a.xlsx').write_bytes(b'x')
    (tmp_path / 'tests' / 't.py').write_text('cpf = "12345678901"')
    assert guard.scan([str(g / 'a.xlsx'), str(tmp_path / 'tests' / 't.py')], root=tmp_path) == []


def test_repo_clean():
    files = subprocess.run(['git', 'ls-files'], cwd=ROOT, capture_output=True, text=True).stdout.split()
    assert guard.scan([str(ROOT / f) for f in files], root=ROOT) == []
