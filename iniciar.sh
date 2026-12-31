#!/bin/sh
# Abre a conversa no navegador. Na primeira vez, prepara um ambiente só deste projeto, em .venv
cd "$(dirname "$0")" || exit 1
if [ ! -f .venv/pronto.txt ]; then
  python3 -c "import sys; sys.exit(sys.version_info < (3, 10))" || { echo "Precisa do Python 3.10 ou mais novo: https://www.python.org/downloads/"; exit 1; }
  echo "Primeira vez neste computador. Estou preparando o ambiente, leva de um a três minutos."
  python3 -m venv .venv || exit 1
  .venv/bin/python -m pip install -q --disable-pip-version-check -r requirements.txt && echo ok > .venv/pronto.txt
fi
exec .venv/bin/python app.py "$@"
