#!/usr/bin/env bash
# Usage : rtl/sim.sh <testbench> <fichiers.vhd...>   (lance dans rtl/build/sim)
set -euo pipefail
R=$(cd "$(dirname "$0")/.." && pwd); T=$1; shift; mkdir -p "$R/rtl/build/sim"; F=(); for f in "$@"; do F+=("$(realpath "$f")"); done
source "$R/tools/oss-cad-suite/environment"; cd "$R/rtl/build/sim"; rm -f work-obj08.cf
cc -c "$R/rtl/sim/glibc_compat.c" -o glibc_compat.o
ghdl -a --std=08 "${F[@]}" && ghdl -e --std=08 -Wl,glibc_compat.o "$T" && ./"$T" --ieee-asserts=disable-at-0 --max-stack-alloc=0
