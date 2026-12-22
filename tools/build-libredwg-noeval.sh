#!/bin/bash
# Rebuilds vendor/libredwg-web/wasm/ from source without eval / new Function (-sDYNAMIC_EXECUTION=0),
# so the page CSP needs no 'unsafe-eval'. Same version and flags as the npm release, plus that one flag.
# Needs: git, gcc, curl, ~3 GB disk. Installs emsdk and autotools under $WORK (no sudo).
set -euo pipefail
VERSION=v0.9.10                         # matches vendor/libredwg-web/dist (npm @mlightcad/libredwg-web@0.9.10)
WORK=${WORK:-$HOME/libredwg-noeval}
OUT=$(cd "$(dirname "$0")/.." && pwd)/vendor/libredwg-web/wasm
mkdir -p "$WORK" && cd "$WORK"

# 1. Emscripten
[ -d emsdk ] || git clone --depth 1 https://github.com/emscripten-core/emsdk.git
(cd emsdk && ./emsdk install latest && ./emsdk activate latest)
source emsdk/emsdk_env.sh

# 2. Autotools (local prefix)
T=$WORK/tools; export PATH=$T/bin:$PATH
if [ ! -x "$T/bin/libtoolize" ]; then
  mkdir -p dl && cd dl
  for u in m4/m4-1.4.19 autoconf/autoconf-2.72 automake/automake-1.17 libtool/libtool-2.5.4; do
    curl -sfLO "https://ftp.gnu.org/gnu/$u.tar.xz"; d=$(basename $u); tar xf $d.tar.xz
    (cd $d && ./configure -q --prefix="$T" && make -j"$(nproc)" && make install)
  done
  cd "$WORK"
fi

# 3. Source and objects
[ -d src ] || git clone https://github.com/mlightcad/libredwg-web.git src
cd src && git checkout -q "$VERSION" && sh autogen.sh
mkdir -p build-wasm && cd build-wasm
emconfigure ../configure CFLAGS="-O2 -sUSE_ZLIB=1 -DNDEBUG" CC=emcc --enable-release --disable-docs \
  --disable-python --disable-bindings --disable-shared --disable-json
emmake make -j"$(nproc)" -C src

# 4. Link: flags from bindings/javascript/script/build-wasm.mjs, plus -sDYNAMIC_EXECUTION=0
em++ ../bindings/javascript/embind/*.cpp src/*.o -O2 -lembind -std=c++17 -Isrc -I../src -I../include \
  -o libredwg-web.js -sALLOW_MEMORY_GROWTH=1 -sINITIAL_MEMORY=1GB -sMAXIMUM_MEMORY=4GB -sMALLOC=mimalloc \
  -sSTACK_SIZE=5MB -sEXPORT_ES6=1 -sMODULARIZE=1 -sEXPORT_NAME=createModule \
  -sEXPORTED_RUNTIME_METHODS=FS,ENV,ccall,cwrap,UTF8ToString,stringToNewUTF8,setValue \
  -sDYNAMIC_EXECUTION=0

if grep -qE 'new Function|[^a-zA-Z_.]eval\(' libredwg-web.js; then echo "eval still present" >&2; exit 1; fi
cp libredwg-web.js libredwg-web.wasm "$OUT/"
echo "OK: $OUT (no eval)"
