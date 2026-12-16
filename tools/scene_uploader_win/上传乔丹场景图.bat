@echo off
chcp 65001 >nul
setlocal
rem rako.im 乔丹场景图自动上传：把运营表拖到这个文件上，或双击后选择表格
rem 缺 Python / Pillow 时先自动安装（install_env.ps1，走国内镜像）
call :findpy
if not defined PY goto install
%PY% -c "import PIL" >nul 2>nul || goto install
goto run

:install
echo 第一次使用，先安装运行环境（Python 3 / Pillow，走国内镜像）……
echo.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0install_env.ps1"
call :findpy
if not defined PY (
  echo.
  echo 运行环境没装好，请看上面的提示。
  pause
  exit /b 1
)
echo.

:run
%PY% -X utf8 "%~dp0scene_uploader.py" %*
echo.
pause
exit /b

:findpy
set "PY="
py -3 -c "import sys" >nul 2>nul && (set "PY=py -3" & goto :eof)
python -c "import sys" >nul 2>nul && (set "PY=python" & goto :eof)
for /d %%D in ("%LOCALAPPDATA%\Programs\Python\Python3*") do if exist "%%D\python.exe" set PY="%%D\python.exe"
goto :eof
