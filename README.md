<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/capa-escuro.svg">
  <img src="docs/img/capa-claro.svg" alt="Matuta, em letras de xilogravura, ao lado de um jabuti de olho fechado com sinais de código no casco" width="100%">
</picture>

# Assistente de programação que pensa em português

100% local no seu Mac, sem internet. É o **Qwen3.5 9B** com instrução curta de programação, raciocínio em português, motor opcional em Rust e um menu que testa o código antes de entregar.

<br>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/pensamento-escuro.svg">
  <img src="docs/img/pensamento-claro.svg" alt="Como o raciocínio começa na pergunta 'Quantos minutos há em 2,5 horas?': Matuta raciocina em português em 40 de 40 perguntas, Qwen em 0 de 40 e Ornith em 8 de 37." width="100%">
</picture>

<br>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/resultados-escuro.svg">
  <img src="docs/img/resultados-claro.svg" alt="Matuta ao lado do Qwen e do Ornith: 53 vs. 45 vs. 47 códigos certos em 100 pedidos; 265 vs. 949 vs. 723 tokens num pedido comum; 36 vs. 36 vs. 39 perguntas gerais; 16,6 s vs. 38,0 s vs. 12,6 s com raciocínio ligado." width="100%">
</picture>

<br>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/motor-escuro.svg">
  <img src="docs/img/motor-claro.svg" alt="Motor em Rust vs. Ollama no Apple M6 de 16 GB: 40,5 vs. 23,4 tokens/s em 100 pedidos, 57,9 vs. 44,5 tokens/s corrigindo código e 4,1 s vs. 7,2 s por resposta. Em 16 pedidos verificados: modo automático 14 de 16 em 27,8 s (6,99 GB), econômico 14 de 16 em 38,8 s (6,35 GB) e versão anterior 11 de 16 em 39,1 s (6,35 GB)." width="100%">
</picture>

<br>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/pilha-escuro.svg">
  <img src="docs/img/pilha-claro.svg" alt="O que há dentro do Matuta: menu de terminal e perfil qwen3.5-pt-codigo (feitos neste projeto) sobre os pesos originais do Qwen3.5 9B. Tudo no seu Mac, via Ollama ou motor em Rust, sem internet." width="100%">
</picture>

<br>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/casos-escuro.svg">
  <img src="docs/img/casos-claro.svg" alt="Fluxo de /casos sim: você confirma os testes sugeridos, o modelo escreve o código e o menu executa se você autorizar. Se passa, a resposta sai; se falha, o erro volta ao modelo em até 3 tentativas." width="100%">
</picture>

<br>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/instalar-escuro.svg">
  <img src="docs/img/instalar-claro.svg" alt="Instalação em dois passos no macOS com Ollama aberto e Python 3: clonar o repositório e rodar scripts/instalar.py; depois usar ollama run qwen3.5-pt-codigo ou ia. Opcional: brew install rust llama.cpp e auxiliar Qwen3.5-0.8B-Q4_K_M.gguf de 533 MB em ~/.cache/matuta/." width="100%">
</picture>

```bash
git clone https://github.com/realcaldeira/matuta.git && cd matuta && python3 scripts/instalar.py
ollama run qwen3.5-pt-codigo   # menu de programação
ia "Quanto é 15% de 80?"       # pergunta rápida
```

<br>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/comandos-escuro.svg">
  <img src="docs/img/comandos-claro.svg" alt="Comandos essenciais no menu: /arquivo, /teste, /exemplos, /casos sim, /motor rust, /memoria economica, /pensar auto, /pensar sim, /foco geral, /foco java ou javascript, /foco devops ou segurança, /config e /salvar." width="100%">
</picture>

<br>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/limites-escuro.svg">
  <img src="docs/img/limites-claro.svg" alt="Limites honestos: confira sempre o código (53–59% na prova aberta, 14 de 16 nos pedidos verificados); contas fora de código podem vir como programa (use o ia); o raciocínio pode encher a janela (3 de 80 no Ollama, 0 de 40 no Rust); testado apenas em Mac M6 de 16 GB." width="100%">
</picture>

---

**Para ir além:** [Guia completo](docs/guia.md) · [Resultados](docs/resultados.md) · [Estudo e método](docs/estudo.md) · [Como reproduzir](docs/reproduzir.md) · [Pendências](PENDENCIAS.md)

<sub>Qwen3.5 é distribuído pela Alibaba sob licença Apache 2.0.</sub>
