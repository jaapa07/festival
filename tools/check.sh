#!/bin/bash
# Verifica erros de script carregando todos os .gd no Godot headless.
cd "$(dirname "$0")/.."
timeout 600 godot --headless --path . --import >/dev/null 2>&1
timeout 300 godot --headless --path . -s tools/godot/check_scripts.gd 2>&1 | grep -E "SCRIPT ERROR|Parse Error|ERROR|CHECK" | grep -v "boot.tscn" | head -${1:-40}
