#!/usr/bin/env bash
cd "$(dirname "$0")" || exit 1
python3 neulbom_launcher.py --check || exit 1
exec python3 neulbom_hub.py
