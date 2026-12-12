"""pytest 根配置：让 tests/ 能导入 app 包。

从 factlens-backend 目录运行 pytest（pytest 会自动加载本文件并把该目录加入 sys.path）。
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
