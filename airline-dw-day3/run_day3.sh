#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")"
mkdir -p logs/day3_hive
exec flock --nonblock logs/day3_hive/.lock python3 benchmark/run_day3.py
