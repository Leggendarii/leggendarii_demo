#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
cd "$ROOT_DIR"

em++ -std=c++11 -O2 \
  -s MODULARIZE=1 \
  -s EXPORT_ES6=1 \
  -s ENVIRONMENT=web,node \
  -s ALLOW_MEMORY_GROWTH=1 \
  -s EXPORTED_FUNCTIONS='["_malloc","_free","_simulation_steps","_simulation_sample_time","_simulate_model"]' \
  CodeGen/main.cpp frontend/wasm_api.cpp \
  -o frontend/simulation-wasm.js
