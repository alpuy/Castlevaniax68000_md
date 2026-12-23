# Akumajou Dracula (X68000) → Mega Drive

Genera una ROM de Mega Drive a partir de tus dos discos del juego. El paquete no contiene datos del juego.
El código 68000 original se reutiliza (parcheado y reubicado); el dibujo, el sonido, los mandos y el disco se sustituyen.

## Uso (Linux o WSL)

    sudo apt install gcc make unzip z80asm gcc-m68k-linux-gnu python3-pip
    pip install numpy pillow capstone
    ./generar.sh disco1.zip disco2.zip      # también acepta .dim

Tarda alrededor de un minuto y crea `akumajou_md.bin` (3,9 MB, SRAM en $200001).
Probado con los volcados "(Disk 1 of 2)[a]" y "(Disk 2 of 2)[a3]".

## Controles

| Mando | Acción |
|---|---|
| Cruceta | mover, agacharse, escaleras |
| A o B | saltar |
| C | látigo |
| TRIGGER FLIP (menú) | opción original para invertir los botones |
| Start | empezar / pausa |

En el menú: elegir jugador, NAME ENTRY y escribir un nombre. La partida se guarda desde GAME OVER → SAVE.

## Cómo está hecho

- `tools/boot, rec, title, fin`: ejecutan el juego original en un emulador mínimo (`emu/x68.c` + Musashi) y capturan qué gráficos usa cada fase.
- `tools/conv, ending`: los convierten a tiles y paletas de Mega Drive.
- `tools/kd, kmap, snd, adp`: adaptan el controlador de sonido KMDRV y las muestras ADPCM.
- `tools/build_md`: reubica y parchea el programa y monta la ROM con el motor de `md/`.

Musashi (Karl Stenerud) se incluye con su licencia en `emu/Musashi/readme.txt`.
