#!/usr/bin/env bash
# Cria o ambiente virtual na primeira vez, instala as dependências e abre o painel.
set -e
cd "$(dirname "$0")"
[ -d .venv ] || python3 -m venv .venv
.venv/bin/python -m pip install -q -r requirements.txt
.venv/bin/python -m streamlit run app.py
