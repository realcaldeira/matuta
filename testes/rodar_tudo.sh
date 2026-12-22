#!/bin/sh
# Refaz a ficha da máquina, a memória, as perguntas gerais, a programação da medição anterior e as imagens.
# A prova de 20 tarefas e a velocidade são à parte (veja "Como reproduzir" no README). Leva cerca de 3 horas em um Mac com 16 GB.
# Precisa do Ollama aberto, do perfil instalado e do Node (para as tarefas de JavaScript).
# Os dois modelos de comparação não vêm no instalador:
#   ollama pull qwen3.5:9b && ollama pull ornith-1.5:9b
# Atenção: testar.py executa o código que o modelo escreveu.
set -e
cd "$(dirname "$0")"
PY="${PYTHON:-python3}"

# Máquina e ficha de cada modelo, como o sistema e o Ollama informam.
"$PY" ambiente.py
"$PY" memoria.py qwen3.5-pt-codigo qwen3.5:9b-q4_K_M ornith-1.5:9b

# Perguntas gerais: 40 perguntas, raciocínio ligado, uma rodada por modelo.
(cd gerais && "$PY" validar_criterios.py)
mkdir -p gerais/respostas
"$PY" gerais/teste_modelo.py qwen3.5:9b         gerais/respostas/original.json
"$PY" gerais/teste_modelo.py qwen3.5:9b-q4_K_M  gerais/respostas/original-q4.json
"$PY" gerais/teste_modelo.py qwen3.5-pt-codigo  gerais/respostas/pt-codigo-atual.json
"$PY" gerais/teste_modelo.py ornith-1.5:9b      gerais/respostas/ornith.json
(cd gerais && "$PY" avaliar.py)

# Programação, medição anterior: 10 tarefas sem raciocínio, seis rodadas, e depois o perfil com o raciocínio ligado.
# Mede o perfil instalado, e as figuras chamam o resultado de "versão de antes": aquele é o do commit f6ce325.
cd programacao
"$PY" validar_corretor.py
"$PY" gerar.py
"$PY" testar.py
"$PY" pensar.py qwen3.5-pt-codigo pensar-portugues.json "raciocínio em português"
"$PY" testar.py pensar-portugues.json

"$PY" ../../docs/graficos.py
