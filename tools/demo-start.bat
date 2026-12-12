@echo off
rem ============================================================
rem FactLens 发布会本地演示启动器（beta 冲刺保底方案）
rem 双击运行：自动启动本地后端 + 打开演示页面，全程不依赖外部部署
rem 依赖：Python（已装 fastapi 等依赖）+ Node（已 npm install）
rem ============================================================
chcp 65001 >nul
cd /d "%~dp0.."

echo [1/3] 启动后端服务 (http://127.0.0.1:8000) ...
start "FactLens Backend" cmd /k "cd /d "%~dp0..\factlens-backend" && python -m uvicorn app.main:app --host 127.0.0.1 --port 8000"

timeout /t 4 /nobreak >nul

echo [2/3] 启动演示页面 (http://127.0.0.1:4173) ...
start "FactLens Demo" cmd /k "cd /d "%~dp0.." && python -m http.server 4173 -d dist-local"

timeout /t 2 /nobreak >nul

echo [3/3] 打开浏览器 ...
start http://127.0.0.1:4173
echo.
echo 演示已启动。核查时后端需访问搜索引擎与大模型接口（需联网）。
echo 关闭演示：直接关掉两个命令行窗口即可。
pause
