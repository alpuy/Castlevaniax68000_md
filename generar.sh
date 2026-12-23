#!/bin/bash
# Uso: ./generar.sh DISCO1 DISCO2   (.dim, o .zip con un .dim dentro)  ->  akumajou_md.bin
set -euo pipefail
[ $# = 2 ] || { echo "uso: $0 disco1.(dim|zip) disco2.(dim|zip)"; exit 1; }
D1=$(realpath "$1"); D2=$(realpath "$2"); cd "$(dirname "$(realpath "$0")")"; export DRA_ROOT="$PWD"
for c in python3 gcc make unzip z80asm m68k-linux-gnu-gcc m68k-linux-gnu-ld; do command -v $c >/dev/null || { echo "falta $c (ver LEEME.md)"; exit 1; }; done
python3 -c 'import numpy,PIL,capstone' || { echo "faltan modulos: pip install numpy pillow capstone"; exit 1; }
mkdir -p out png snd files files1 disco1 disco2
sacar(){ case "$1" in *.zip|*.ZIP) unzip -oq "$1" -d "$2"; f=$(find "$2" -iname '*.dim' | head -1);; *) f="$1";; esac; [ -n "$f" ] || { echo "no hay ningun .dim en $1"; exit 1; }; python3 -I tools/dim.py "$f" "$3" >/dev/null; }
echo "[1/6] extraer discos"; sacar "$D1" disco1 files1; sacar "$D2" disco2 files
[ -f files1/DRA.X ] && [ -f files/BLK1_V.DAT ] || { echo "los discos no son los esperados (el primero debe contener DRA.X y el segundo BLK1_V.DAT)"; exit 1; }
py(){ python3 -I tools/$1.py "${@:2}" >out/$1.log 2>&1 || { echo "fallo en $1, ver out/$1.log"; tail -5 out/$1.log; exit 1; }; }
echo "[2/6] compilar el emulador de apoyo"
make -s -C emu/Musashi m68kmake; (cd emu/Musashi && ./m68kmake >/dev/null)
(cd emu && gcc -O2 -w -shared -fPIC -o x68.so x68.c Musashi/m68kcpu.c Musashi/m68kops.c Musashi/m68kdasm.c Musashi/softfloat/softfloat.c -lm)
echo "[3/6] capturar datos del original"; py boot; py rec & a=$!; py fin & c=$!; wait $a; wait $c; py extra & a=$!; py vuelos & b=$!; wait $a; wait $b; py salas; py cubre
echo "[4/6] convertir graficos"; py conv & a=$!; py ending & b=$!; py tw; wait $a; wait $b; py intro
echo "[5/6] sonido"; z80asm md/z80.asm -o snd/z80.bin; py kd; py kmap
echo "[6/6] montar la ROM"; py build_md; cp out/dracula_md.bin akumajou_md.bin; rm -f fin.pkl
echo "listo: $PWD/akumajou_md.bin"
