@echo off
rem Cria o ambiente virtual na primeira vez, instala as dependencias e abre o painel.
cd /d "%~dp0"
if not exist .venv python -m venv .venv
.venv\Scripts\python -m pip install -q -r requirements.txt
.venv\Scripts\python -m streamlit run app.py
pause
