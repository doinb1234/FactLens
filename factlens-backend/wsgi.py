"""PythonAnywhere WSGI 引导（模板；服务器上的实际版本由部署脚本生成，含密钥）。

PythonAnywhere 免费版要点：
- 使用 a2wsgi 把 FastAPI(ASGI) 包成 WSGI；
- 环境变量在导入 app 前设置（PA 上没有 .env，密钥不进仓库）；
- 免费账号出网走 PA 代理，常规搜索引擎多被反爬，因此把检索源
  切到维基百科 JSON 接口（PA 服务器在海外，可达且稳定）。
"""

import os
import sys

_HOME = os.path.expanduser("~")
sys.path.insert(0, _HOME)
# pip install --user 的安装位置（免费版无 virtualenv 时的兜底）
sys.path.insert(0, f"{_HOME}/.local/lib/python3.12/site-packages")

# ---- 环境变量（服务器版会在此处注入真实值）----
os.environ.setdefault("LLM_API_KEY", "")
os.environ.setdefault("LLM_BASE_URL", "https://api.deepseek.com")
os.environ.setdefault("LLM_MODEL", "deepseek-v4-pro")
os.environ.setdefault("SEARCH_API", "https://zh.wikipedia.org/w/api.php")
os.environ.setdefault("SEARCH_RESULT_BASE", "https://zh.wikipedia.org/wiki/")
os.environ.setdefault("SEARCH_RESULTS_PER_CLAIM", "4")

# 注意：a2wsgi>=1.10 的 WSGIMiddleware 是 WSGI→ASGI 方向，
# 部署到 WSGI 服务器（uWSGI）要用 ASGIMiddleware（ASGI→WSGI）。
from a2wsgi import ASGIMiddleware  # noqa: E402

from app.main import app  # noqa: E402

application = ASGIMiddleware(app)
