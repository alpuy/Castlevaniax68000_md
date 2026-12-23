# Akumajou Dracula (X68000) → Mega Drive

Genera una ROM de Mega Drive a partir de tus dos discos del juego. El paquete no contiene datos del juego.
El código 68000 original se reutiliza (parcheado y reubicado); el dibujo, el sonido, los mandos y el disco se sustituyen.

## Uso (Linux o WSL)

    sudo apt install gcc make unzip z80asm gcc-m68k-linux-gnu python3-pip
    pip install numpy pillow capstone
    ./generar.sh disco1.zip disco2.zip      # también acepta .dim

Tarda unos cinco minutos y crea `akumajou_md.bin` (4 MB, SRAM en $200001).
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

En el título, SOUND MODE abre la prueba de sonido (izquierda y derecha eligen canción, un botón la toca). Cualquier botón salta la introducción.

## Velocidad

Medido en emulador con mandos automáticos: la lógica va a 59-60 ticks por segundo en las 24 fases jugando de forma normal.
Si un tick no cabe en un cuadro se omite esa imagen, no el tick; ocurre sobre todo en las fases 3, 18 y 22.
Excepciones: la entrada del dragón de la fase 6 va lenta unos segundos y la transformación de Drácula va a 20-40 ticks por segundo durante unos 18 segundos.

## Diferencias con el original

- Hay menos colores (61 en pantalla), así que algunos tonos cambian: paredes más grises en las 19-21 y algo verdosas en las 22 y 24, mapa algo rosado.
- La introducción son seis imágenes fijas con fundidos (el original mueve la cámara) y es más corta. El derrumbe del castillo del final va en 13 pasos.
- El agua translúcida se imita: en la fase 6 cambiando la paleta a mitad de pantalla (borde recto, sin olas) y en las fases 4 y 5 con un color ya mezclado.
- Fases 1 (interior) y 3: la noche tras las ventanas es un color liso; el original usa ahí una tercera capa que la consola no tiene.
- Caben 64 sprites (el original usa hasta 128): si sobran, parpadean por turnos, nunca los del personaje. Se nota en el puente del final de la fase 1.
- Las gotas de la fuente (7), la nieve de la jefa (9) y las chispas de la galería y de la Muerte (21) se hacen con sprites: hay menos que en el original.
- Los objetos que el original gira por software (árbol, ácido, engranajes, puente, guillotina, balanza) usan posturas ya giradas.
- La galería de la fase 21 siempre enseña el paisaje de invierno; el original lo elige según el mes del reloj.
- Las agujas del reloj de la fase 15 marcan una hora cualquiera: el original usa la del ordenador.
- Al cruzar las puertas de la fase 22, parte de la pared no se oscurece a la vez que el resto.

## Cómo está hecho

- `tools/boot, rec, fin`: ejecutan el juego original en un emulador mínimo (`emu/x68.c` + Musashi) y capturan qué gráficos usa cada fase.
- `tools/extra, vuelos, salas, cubre`: capturan los objetos giratorios, recorren cada fase hasta el final cruzando sus puertas y anotan qué gráficos y paletas carga.
- `tools/conv, ending, intro`: los convierten a tiles y paletas de Mega Drive.
- `tools/kd, kmap, snd, adp`: adaptan el controlador de sonido KMDRV y las muestras ADPCM.
- `tools/build_md`: reubica y parchea el programa y monta la ROM con el motor de `md/`.

Musashi (Karl Stenerud) se incluye con su licencia en `emu/Musashi/readme.txt`.
