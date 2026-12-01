#!/bin/bash
# Gera todos os personagens em paralelo (4 processos).
cd "$(dirname "$0")/.."
for c in "$@"; do echo $c; done | xargs -P 4 -I{} sh -c 'blender -b -P tools/blender/characters.py -- {} 2>&1 | grep -E "EXPORTED|Error|Traceback"'
