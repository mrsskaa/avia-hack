@echo off
chcp 65001 >nul
cd /d "%~dp0scripts"
echo Компьютер 2 из 3: Индигирка, Колыма, Вилюй. Можно закрыть окно и запустить снова — продолжит с места остановки.
where py 1>nul 2>nul && (py -3 build_rivers_dataset.py --end 2026-11-30 --rivers indigirka,kolyma,vilyuy %* & goto end)
if exist "%USERPROFILE%\anaconda3\python.exe" ("%USERPROFILE%\anaconda3\python.exe" build_rivers_dataset.py --end 2026-11-30 --rivers indigirka,kolyma,vilyuy %* & goto end)
if exist "C:\ProgramData\anaconda3\python.exe" ("C:\ProgramData\anaconda3\python.exe" build_rivers_dataset.py --end 2026-11-30 --rivers indigirka,kolyma,vilyuy %* & goto end)
where python 1>nul 2>nul && (python build_rivers_dataset.py --end 2026-11-30 --rivers indigirka,kolyma,vilyuy %* & goto end)
echo Python не найден. Откройте Anaconda Prompt и выполните: python scripts\build_rivers_dataset.py
:end
pause
