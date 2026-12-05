@echo off
chcp 65001 >nul
cd /d "%~dp0scripts"
echo Компьютер 3 из 3: Алдан, Печора, Нижняя Тунгуска. Можно закрыть окно и запустить снова — продолжит с места остановки.
where py 1>nul 2>nul && (py -3 build_rivers_dataset.py --end 2026-11-30 --rivers aldan,pechora,n_tunguska %* & goto end)
if exist "%USERPROFILE%\anaconda3\python.exe" ("%USERPROFILE%\anaconda3\python.exe" build_rivers_dataset.py --end 2026-11-30 --rivers aldan,pechora,n_tunguska %* & goto end)
if exist "C:\ProgramData\anaconda3\python.exe" ("C:\ProgramData\anaconda3\python.exe" build_rivers_dataset.py --end 2026-11-30 --rivers aldan,pechora,n_tunguska %* & goto end)
where python 1>nul 2>nul && (python build_rivers_dataset.py --end 2026-11-30 --rivers aldan,pechora,n_tunguska %* & goto end)
echo Python не найден. Откройте Anaconda Prompt и выполните: python scripts\build_rivers_dataset.py
:end
pause
