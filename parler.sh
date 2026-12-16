#!/bin/bash
# Terminal vers Karl (115200 8N1). Ctrl-C : couper la reponse. Ctrl-] : quitter.
cd "$(dirname "$0")" && exec .venv/bin/python -m serial.tools.miniterm --eol CR /dev/serial/by-id/*Digilent*if01* 115200
