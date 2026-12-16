@echo off
chcp 65001 >nul
rem rako.im 乔丹场景图自动上传：把运营表拖到这个文件上，或双击后选择表格
where py >nul 2>nul
if %errorlevel%==0 (
  py -3 -X utf8 "%~dp0scene_uploader.py" %*
) else (
  python -X utf8 "%~dp0scene_uploader.py" %*
)
echo.
pause
