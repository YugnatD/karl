#!/usr/bin/env bash
set -euo pipefail
R=$(cd "$(dirname "$0")/../../.." && pwd); B=${OUT:-$R/rtl/build/core}; mkdir -p "$B"; source "$R/tools/oss-cad-suite/environment"; cd "$R/rtl"
rm -f "$B/karl_core.v"
yosys -q -m ghdl -p "ghdl --std=08 -gBOOT_WAIT=8192 lib/rom_pkg.vhd lib/dsp_macc.vhd lib/matvec.vhd lib/ram_sdp.vhd lib/rom_sync.vhd lib/scalar_unit.vhd lib/karl_core.vhd -e karl_core; write_verilog -noattr $B/karl_core.v" 2>&1 | grep -iE 'error|latch' -A4 || true
cp sim/core/* "$B"; cd "$B"; verilator -O3 --x-initial 0 -Wno-fatal -Wno-lint --cc --exe --build -j 8 -CFLAGS "-O3 -march=native" --top-module karl_core karl_core.v DSP48E1.v tb.cpp > verilator.log 2>&1 || { grep -E 'rror' verilator.log | head; exit 1; }
