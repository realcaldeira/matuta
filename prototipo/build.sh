set -eu
cd "$(dirname "$0")"
prefix=${LLAMA_PREFIX:-/opt/homebrew/opt/llama.cpp}
out=${1:?Provide an output path}
built=$(basename "$(cd "$prefix" && pwd -P)")
built=${built%_*}  # o Homebrew acrescenta _1 ao refazer o pacote, e o llama_version() não
clang -O3 -DLLAMA_BUILT="\"$built\"" -I "$prefix/include" -I "${GGML_PREFIX:-/opt/homebrew/opt/ggml}/include" -c bridge.c -o "$out.o"
rustc --edition 2024 -O main.rs -C "link-arg=$out.o" -L "$prefix/lib" -l llama -C "link-arg=-Wl,-rpath,$prefix/lib" -o "$out"
rm -f "$out.o"
