@echo off
chcp 65001 >nul
cd /d "%~dp0scripts"
echo Сборка таблиц из папки raw (без интернета). Перед запуском сложите в raw файлы со всех трёх компьютеров.
where py 1>nul 2>nul && (py -3 build_rivers_dataset.py --only-build %* & goto end)
if exist "%USERPROFILE%\anaconda3\python.exe" ("%USERPROFILE%\anaconda3\python.exe" build_rivers_dataset.py --only-build %* & goto end)
if exist "C:\ProgramData\anaconda3\python.exe" ("C:\ProgramData\anaconda3\python.exe" build_rivers_dataset.py --only-build %* & goto end)
where python 1>nul 2>nul && (python build_rivers_dataset.py --only-build %* & goto end)
echo Python не найден. Откройте Anaconda Prompt и выполните: python scripts\build_rivers_dataset.py
:end
pause
