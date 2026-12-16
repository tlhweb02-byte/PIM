@echo off
chcp 65001 >nul
rem 一键安装运行环境：Python 3（国内镜像下载、核对官方校验值和数字签名）+ Pillow（pip 设为清华镜像）
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0install_env.ps1"
echo.
pause
