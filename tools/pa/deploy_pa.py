"""FactLens 后端部署脚本（PythonAnywhere 免费版，beta 冲刺实际方案）。

用法：
    set PA_TOKEN=<你的 PA API token>          （可选 set PA_USER=<PA用户名>）
    python tools/pa/deploy_pa.py

说明：
- 文件上传：PA API 的 multipart 上传（字段名 content），目录自动创建；
- WSGI 写入：/var/www/<用户名>_pythonanywhere_com_wsgi.py 可直接经 API 读写，
  脚本从本地 factlens-backend/.env 读取密钥注入服务器（密钥不进仓库）；
- 依赖安装只需一次：首次在 PA 网页 Bash 控制台执行
  `python3.12 -m pip install --user -r requirements.txt`；
- 免费账号不支持定时任务、API 控制台不执行进程，因此脚本只做上传/写入/重载。

验证：https://<PA用户名>.pythonanywhere.com/api/health 应返回
{"status":"ok","used_llm":true,...}
"""

import json
import os
import pathlib
import sys
import time
import urllib.error
import urllib.request

TOKEN = os.environ.get("PA_TOKEN", "").strip()
USER = os.environ.get("PA_USER", "doinb1234").strip()
API = f"https://www.pythonanywhere.com/api/v0/user/{USER}"

BACKEND = pathlib.Path(__file__).resolve().parents[2] / "factlens-backend"
FILES_TO_UPLOAD = [
    "app/__init__.py",
    "app/main.py",
    "app/agent.py",
    "app/config.py",
    "app/llm.py",
    "app/searcher.py",
    "app/impact.py",
    "requirements.txt",
]


def req(method: str, path: str, body: bytes = None, ctype: str = "application/json",
        timeout: int = 60):
    url = f"{API}{path}"
    headers = {"Authorization": f"Token {TOKEN}"}
    if body is not None:
        headers["Content-Type"] = ctype
    r = urllib.request.Request(url, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(r, timeout=timeout) as resp:
            return resp.status, resp.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def upload_file(path: str, data: bytes) -> int:
    """PA 文件上传：multipart，字段名 content（文件名被忽略）。"""
    boundary = "----FactLensUploadBoundary----"
    body = (
        f"--{boundary}\r\n"
        'Content-Disposition: form-data; name="content"; filename="f"\r\n'
        "Content-Type: text/plain\r\n\r\n"
    ).encode("utf-8") + data + f"\r\n--{boundary}--\r\n".encode("utf-8")
    code, _ = req("POST", f"/files/path/{path}", body,
                  ctype=f"multipart/form-data; boundary={boundary}")
    return code


def read_env() -> dict:
    env = {}
    p = BACKEND / ".env"
    if p.exists():
        for line in p.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, _, v = line.partition("=")
                env[k.strip()] = v.strip().strip('"').strip("'")
    return env


def main():
    if not TOKEN:
        sys.exit("请先设置环境变量 PA_TOKEN")
    env = read_env()
    if not env.get("LLM_API_KEY"):
        sys.exit("未在 factlens-backend/.env 找到 LLM_API_KEY")

    print("== 1/3 上传代码（multipart）==")
    for rel in FILES_TO_UPLOAD:
        code = upload_file(f"home/{USER}/{rel}", (BACKEND / rel).read_bytes())
        print(f"  {rel}: {code}")

    print("== 2/3 写入 WSGI 引导（含密钥，仅存服务器）==")
    secret_lines = "\n".join(
        f'os.environ.setdefault("{k}", "{v}")'
        for k, v in env.items()
        if k in ("LLM_API_KEY", "LLM_BASE_URL", "LLM_MODEL",
                 "SEARCH_API", "SEARCH_RESULT_BASE", "SEARCH_RESULTS_PER_CLAIM")
    )
    wsgi_content = f'''import os, sys
_HOME = "/home/{USER}"
sys.path.insert(0, _HOME)
sys.path.insert(0, _HOME + "/.local/lib/python3.12/site-packages")
{secret_lines}
from a2wsgi import ASGIMiddleware
from app.main import app
application = ASGIMiddleware(app)
'''
    code = upload_file(f"var/www/{USER}_pythonanywhere_com_wsgi.py",
                       wsgi_content.encode("utf-8"))
    print(f"  /var/www/{USER}_pythonanywhere_com_wsgi.py: {code}")

    print("== 3/3 重载并验证 ==")
    code, resp = req("POST", f"/webapps/{USER}.pythonanywhere.com/reload/")
    print(f"  reload -> {code} {resp[:120]}")
    time.sleep(6)
    try:
        r = urllib.request.Request(
            f"https://{USER}.pythonanywhere.com/api/health",
            headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(r, timeout=90) as resp:
            body = resp.read().decode("utf-8")
        print(f"  health -> {resp.status} {body[:200]}")
        if '"status":"ok"' in body.replace(" ", ""):
            print("\n✅ 部署成功！线上地址: https://%s.pythonanywhere.com" % USER)
        else:
            print("\n⚠ 健康检查内容异常，请查看 PA 网页的 error.log")
    except Exception as e:
        print(f"  health 失败: {e}")
        print("  错误日志: https://www.pythonanywhere.com/user/%s/files/var/log/" % USER)


if __name__ == "__main__":
    main()
