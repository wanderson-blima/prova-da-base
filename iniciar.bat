@echo off
rem Dois cliques abrem a conversa no navegador. Na primeira vez, prepara um ambiente só deste projeto, em .venv
chcp 65001 >nul
cd /d "%~dp0"
set "PY=python"
where py >nul 2>nul && set "PY=py -3"
if exist ".venv\pronto.txt" goto abrir
%PY% -c "import sys; sys.exit(sys.version_info < (3, 10))" >nul 2>nul || goto sem_python
echo Primeira vez neste computador. Estou preparando o ambiente, leva de um a três minutos.
%PY% -m venv .venv || goto sem_python
".venv\Scripts\python.exe" -m pip install -q --disable-pip-version-check -r requirements.txt && echo ok> ".venv\pronto.txt"
if not exist ".venv\pronto.txt" echo Faltou instalar alguma coisa. Sem isso não dá para ler PDF nem usar a API, mas o resto funciona.
:abrir
".venv\Scripts\python.exe" app.py %*
if errorlevel 1 pause
exit /b
:sem_python
echo Precisa do Python 3.10 ou mais novo: https://www.python.org/downloads/
pause
