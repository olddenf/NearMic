@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ========================================
echo   NearMic - 手机语音输入电脑
echo ========================================
echo.
echo 用法:
echo   run             使用轻量模型启动
echo   run large       使用高精度大模型启动（需首次下载 ~1.3GB）
echo.
echo 步骤:
echo   1. 手机打开 NearMic，点「启动」
echo   2. 把光标放在输入位置
echo   3. 对着手机说话
echo.
echo 按 Ctrl+C 退出
echo ========================================
echo.

if /i "%1"=="large" (
    echo 正在启动（高精度模式）...
    python main.py console large
) else (
    python main.py console small
)

pause
