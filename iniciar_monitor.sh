#!/bin/sh
cd "$(dirname "$0")" || exit 1
exec python3 ina226_monitor.py
