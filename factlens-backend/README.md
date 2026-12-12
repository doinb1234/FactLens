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

## 部署上线（Vercel，beta 冲刺方案）
1. 把代码推到团队 GitHub 仓库（`yyue62353-lab/FactLens`）
2. 打开 https://vercel.com → 用 GitHub 账号登录 → **Add New… → Project**
3. 导入仓库 `yyue62353-lab/FactLens`（或你的 fork）
4. 配置：
   - Framework Preset：**Other**
   - Root Directory：**`factlens-backend`**
   - 其余默认
5. Environment Variables 添加（项目 Settings → Environment Variables）：
   - `LLM_API_KEY`：你的大模型 key
   - `LLM_BASE_URL`：默认 `https://open.bigmodel.cn/api/paas/v4`（用别的模型就改）
   - `LLM_MODEL`：默认 `glm-4.7-flash`
   - （可选）`SEARCH_API` / `SEARCH_RESULT_BASE`：切换检索源
6. Deploy，得到 `https://<项目名>.vercel.app`
7. 验证：访问 `https://<项目名>.vercel.app/api/health` 应返回 `{"status":"ok",...}`
8. 前端 `src/App.vue` 里的默认 `API_BASE` 指向该地址（或构建时设 `VITE_API_BASE`），重新部署前端

> Vercel 免费版无休眠问题；单次函数最长 60 秒（已在 vercel.json 配置），
> 核查一般在 10~30 秒内返回。若某次请求超时，前端会提示并可一键重试。

## 部署上线（Render 免费，备选）
1. 到 https://render.com 用 GitHub 登录 → New + → Web Service → 选择仓库
2. Root Directory：`factlens-backend`；Build：`pip install -r requirements.txt`；
   Start：`uvicorn app.main:app --host 0.0.0.0 --port 8000`；Instance Type：Free
3. Environment 添加 `LLM_API_KEY`、`LLM_BASE_URL`、`LLM_MODEL`
4. 免费实例闲置 15 分钟会休眠，演示前先访问一次后端地址唤醒（约 30 秒冷启动）
