#!/bin/sh
# Roda o benchmark inteiro e refaz as imagens. Leva cerca de 3 horas em um Mac com 16 GB.
# Precisa do Ollama aberto, dos perfis instalados e do Node (para as tarefas de JavaScript).
# O modelo de referência não vem no instalador: ollama pull ornith-1.5:9b
# Atenção: testar.py executa o código que o modelo escreveu.
set -e
cd "$(dirname "$0")"
PY="${PYTHON:-python3}"

# Máquina e ficha de cada modelo, como o sistema e o Ollama informam.
"$PY" ambiente.py

# Perguntas gerais: 40 perguntas, raciocínio ligado, uma rodada por modelo.
(cd gerais && "$PY" validar_criterios.py)
mkdir -p gerais/respostas
"$PY" gerais/teste_modelo.py qwen3.5:9b         gerais/respostas/original.json
"$PY" gerais/teste_modelo.py qwen3.5:9b-q4_K_M  gerais/respostas/original-q4.json
"$PY" gerais/teste_modelo.py qwen3.5-pt         gerais/respostas/pt.json
"$PY" gerais/teste_modelo.py qwen3.5-pt-preciso gerais/respostas/pt-preciso.json
"$PY" gerais/teste_modelo.py qwen3.5-pt-codigo  gerais/respostas/pt-codigo.json
"$PY" gerais/teste_modelo.py ornith-1.5:9b      gerais/respostas/ornith.json
(cd gerais && "$PY" avaliar.py)

# Programação: 10 tarefas sem raciocínio, e depois só o perfil de código com o raciocínio ligado.
cd programacao
"$PY" validar_corretor.py
"$PY" gerar.py
"$PY" testar.py
"$PY" pensar.py qwen3.5-pt-codigo pensar-portugues.json "raciocínio em português"
"$PY" testar.py pensar-portugues.json

"$PY" ../../docs/graficos.py
