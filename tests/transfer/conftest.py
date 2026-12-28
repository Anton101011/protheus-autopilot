import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from tasks.transfer import core, settings  # noqa: E402

sys.modules['transfer_core'] = core      # 原调动工具的测试按旧模块名导入
sys.modules['settings'] = settings
