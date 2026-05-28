@echo off
chcp 65001 >nul
title 无限链接 V5.0 Canvas 裂变画布

echo ============================================
echo   无限链接 V5.0 Canvas 裂变画布
echo   启动中...
echo ============================================

cd /d "%~dp0"

REM 检查 Python 环境
where python >nul 2>&1
if %errorlevel% neq 0 (
    echo [错误] 未找到 Python，请确保已安装 Python 3.12+
    pause
    exit /b 1
)

REM 安装依赖（如需要）
if not exist "src\.setup_done" (
    echo [首次运行] 安装 Python 依赖...
    pip install -r src/requirements.txt --quiet
    echo done > src\.setup_done
)

REM 启动主程序
cd src
python native_client_app.py
cd ..

pause
