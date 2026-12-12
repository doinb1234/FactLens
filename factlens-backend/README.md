# FactLens 智能体后端

用户输入一个说法 → 拆解成可核查的断言 → 联网检索证据 → AI 判定真伪（属实/不实/部分属实/无法核实）→ 返回带证据链与“现实影响分析”的核查报告。

## 目录结构
```
factlens-backend/
├── app/
│   ├── main.py       # FastAPI 服务入口，提供 POST /api/check、GET /api/health
│   ├── agent.py      # 智能体编排：拆解→检索→判定→报告（无 key 自动降级）
│   ├── llm.py        # 大模型调用（智谱/DeepSeek/豆包/Kimi/OpenAI 通用）
│   ├── searcher.py   # 联网检索（默认 DuckDuckGo，可用 SEARCH_API 切换）+ 相关性排序
│   ├── impact.py     # 现实影响模块：历史事件与来源核对（防编造）、潜在影响（标注推测）
│   └── config.py     # 配置（自动读取 .env，环境变量优先）
├── api/index.py      # Vercel 无服务器入口
├── vercel.json       # Vercel 配置（重写规则 + 60s 超时）
├── tests/            # pytest 自动化单元测试
├── requirements.txt      # 生产依赖（Vercel 只装这个）
├── requirements-dev.txt  # 本地开发/测试依赖
├── conftest.py
├── .env.example      # 配置示例（复制为 .env 填写；.env 已被 gitignore，勿提交）
└── .gitignore
```

## 本地运行
```bash
pip install -r requirements-dev.txt
# 复制 .env.example 为 .env 并填入 LLM_API_KEY（不填也能跑，但会降级为保守规则）
uvicorn app.main:app --host 0.0.0.0 --port 8000
```
- 健康检查：`GET http://localhost:8000/api/health`
- 核查接口：`POST http://localhost:8000/api/check`，请求体 `{"text": "待核查内容"}`
- 接口文档：`http://localhost:8000/docs`

## 自动化测试（pytest）
```bash
pip install -r requirements-dev.txt
pytest tests/ -v
```
覆盖模块：config（.env 解析与优先级）、searcher（查询切分、相关性排序、去重、容错）、
impact（来源核对防编造、去重、截断、空结果兜底）、agent（断言拆解、保守判定、完整流程）、
main（接口校验、成功路径与 500 兜底）。

## 大模型 key（强烈建议配置）
没有 key 时后端自动降级为“搜索 + 规则判定”（也能跑，但结论偏保守）。
推荐**智谱 GLM 免费模型**：
1. 打开 https://open.bigmodel.cn 用手机号注册登录
2. 左侧「API 密钥」→ 创建 → 复制 `sk-` 开头的 key
3. 无需充值，免费模型直接可用
4. 填入 `.env` 的 `LLM_API_KEY`（或部署平台的环境变量）

## 部署上线（PythonAnywhere 免费版，beta 冲刺实际方案）

> 选型背景：Vercel 服务器在国内网络不可达；Render 免费服务要求绑定信用卡；
> PythonAnywhere 免费、免卡、国内可访问，alpha 期间已验证。

线上地址：**https://doinb1234.pythonanywhere.com**（健康检查 `/api/health`）。

首次部署步骤：
1. 在 pythonanywhere.com 注册免费账号，Web 标签 → Add a new web app →
   **Manual configuration** → Python 3.12（免费域名）；
2. Account → API token 创建一个 token；
3. 本机设置 `PA_TOKEN`、`PA_USER`（PA 用户名）环境变量后运行
   `python tools/pa/deploy_pa.py`：通过 PA API 上传 app 代码 → 写入 /var/www
   的 WSGI 引导（含密钥，仅存服务器）→ 重载 web 应用 → 输出健康检查结果；
4. 依赖安装（仅首次）：在 PA 网页 Bash 控制台执行一次
   `python3.12 -m pip install --user -r requirements.txt`。

注意事项（都是踩过的坑）：
- **a2wsgi 1.10 起 `WSGIMiddleware` 是 WSGI→ASGI 方向**，PA（uWSGI/WSGI）要
  用 `ASGIMiddleware` 把 FastAPI 包成 WSGI（见 `wsgi.py`）；
- PA 免费账号出网走代理，常规搜索引擎被反爬：服务器环境已把检索源切到
  维基百科 JSON 接口（`SEARCH_API`/`SEARCH_RESULT_BASE`），检索层会用
  「整句 + 内容词短查询」多路查询保证命中相关词条；
- 免费版每天 100 CPU 秒（每次核查实际 CPU 占用约 2~5 秒，够日常演示）；
- 免费 web 应用有到期时间（约一个月），到期前在 PA 网页上点击续期即可。

## 部署上线（备选：Vercel / Render）

- **Vercel**：仓库已备好 `vercel.json` 与 `api/index.py`（Root Directory 选
  `factlens-backend`）。注意国内网络访问不了 vercel.com，需海外网络操作。
- **Render**：仓库根目录有 `render.yaml` 蓝图（Console → Blueprint → Apply）。
  注意免费服务要求绑定信用卡。
