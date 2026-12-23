 .include "engs.inc"
 .text
 .global _start,ints
_start: move.w #0x2700,%sr
 suba.l %sp,%sp
 tst.l 0xA10008
 move.b 0xA10001,%d0
 andi.b #15,%d0
 beq.s 1f
 move.l #0x53454741,0xA14000
1: move.w #0x100,0xA11100
 move.w #0x100,0xA11200
 move.b #0x40,0xA10009
 move.b #0x40,0xA10003
 lea 0xFF0000,%a0
 move.w #0x3EFF,%d0
 moveq #0,%d1
2: move.l %d1,(%a0)+
 dbra %d0,2b
 move.w #0,0xA11100
 lea T_TVINIT,%a0
 lea 0xFF4C00,%a1
 move.w #TVLEN/2-1,%d0
3: move.w (%a0)+,(%a1)+
 dbra %d0,3b
 jsr c_init
 move.w #0x2000,%sr
 jmp TEXT+0x128

 .macro CW name,func
 .global \name
\name: movem.l %d0-%d7/%a0-%a6,-(%sp)
 move.l %sp,-(%sp)
 jsr \func
 addq.l #4,%sp
 movem.l (%sp)+,%d0-%d7/%a0-%a6
 rts
 .endm
 CW h_lze,c_lze
 CW h_file,c_file
 CW h_save,c_save
 CW h_map,c_map
 CW h_3954,c_3954
 CW h_3850,c_cp256
 CW h_3890,c_cp128
 CW h_38b0,c_cp64
 CW h_38d2,c_fill
 CW h_clr2,c_clr2
 CW h_clr0,c_clr0
 CW h_clr1,c_clr1
 CW h_txt0,c_txtclr0
 CW h_txt4,c_txtclr4
 CW h_char,c_char
 CW h_bgm,c_bgm
 CW h_vsA,c_vsA
 CW h_vsB,c_vsB
 CW h_vsC,c_vsC
 CW h_vsD,c_vsD
 CW h_vcA,c_vcA
 CW h_vcB,c_vcB
 CW h_clm5,c_clm5
 CW h_clm7,c_clm7
t_8: movem.l %d0-%d7/%a0-%a6,-(%sp)
 move.l %sp,-(%sp)
 jsr c_t8
 addq.l #4,%sp
 movem.l (%sp)+,%d0-%d7/%a0-%a6
 rte
t_9: movem.l %d0-%d7/%a0-%a6,-(%sp)
 move.l 62(%sp),%a0
 moveq #0,%d0
 move.w (%a0)+,%d0
 move.l %a0,62(%sp)
 move.l %sp,%a0
 move.l %d0,-(%sp)
 move.l %a0,-(%sp)
 jsr c_t9
 addq.l #8,%sp
 movem.l (%sp)+,%d0-%d7/%a0-%a6
 rte
 .global t_8,t_9
 .global h_pause,h_post
h_pause: tst.b startp
 rts
h_post: addq.w #1,0xFF0CAA
 jsr c_tick
 tst.w pend
 beq.s 1f
 cmpi.w #30,hambre    | el bucle principal lleva 30 cuadros sin turno: no se encadena
 bcc.s 1f
 subq.w #1,pend      | el tick se paso de un cuadro: el siguiente empieza ya (se recuperan hasta 2)
 bsr readpad
 addq.l #4,%sp
 .global h_next
h_next: jmp TEXT+0x1834
1: rts
 .global h_rts
h_rts: rts
| puertas: con la escena ya en negro (o al acabar de cruzar un porton) el juego borra los objetos ($175fe). Es el momento de
| cambiar a los graficos de la sala nueva; los portones no repintan, asi que se hace aqui con la pantalla apagada un instante
 .global h_sala,h_fin1,h_fin2,h_fin3
h_sala: movem.l %d0-%d7/%a0-%a6,-(%sp)
 moveq #0,%d0
 move.w 0x1C(%a0),%d0
 move.l %d0,-(%sp)
 jsr c_sala
 addq.l #4,%sp
 movem.l (%sp)+,%d0-%d7/%a0-%a6
 lea 0xFF0D16,%a1
 move.w #0x3F,%d1
 jmp TEXT+0x17608
repin: tst.w redib
 beq.s 1f
 clr.w redib
 movem.l %d0-%d7/%a0-%a6,-(%sp)
 jsr TEXT+0x4294a
 movem.l (%sp)+,%d0-%d7/%a0-%a6
 move.w #0x8174,0xC00004
1: rts
h_fin1: jsr TEXT+0x14752
 bsr.s repin
 jmp TEXT+0x144f0
h_fin2: move.w #0x200,0xFF0AB0
 bsr.s repin
 jmp TEXT+0x144f0
h_fin3: jsr TEXT+0x14752
 bsr.s repin
 jmp TEXT+0x1454e
| el bucle principal da una vuelta con un mecanismo activo (cd4): se pone a cero su cuenta de espera
 .global h_lat
h_lat: move.w #1,0xFF0CD6
 clr.w hambre
 rts

 .global h_build,build,palhalf,chconv
| el original sube los graficos del protagonista al empezar el cuadro que muestra esta lista ($415ec los encola y $41728 los
| sube): aqui se hace antes de montarla, para que pose y colocacion salgan en la misma imagen
h_build: movem.l %d0-%d7/%a0-%a6,-(%sp)
 jsr TEXT+0x415ec
 jsr TEXT+0x41728
 jsr c_build
 movem.l (%sp)+,%d0-%d7/%a0-%a6
 rts
| build(s,e,lin): lista de sprites X68000 -> tabla de sprites del VDP; devuelve cuantos
build: movem.l %d2-%d7/%a2-%a6,-(%sp)
 move.l 48(%sp),%a0
 move.l 56(%sp),%a5
 move.l 52(%sp),-(%sp)
 lea A_SAT,%a1
 lea T_YT0,%a2          | y del X68000 -> y del VDP, o -1 si no se ve
 tst.w boxmode
 beq.s 1f
 lea T_YT1,%a2
1: lea A_SLOTPAL,%a3
 lea A_CAGE,%a4
 lea A_SLOTCACHE,%a6
 move.w #0x501,%d7      | tamano 2x2 y enlace al siguiente
 move.w frame,%d6
1: cmpa.l (%sp),%a0
 bcc 9f
 movem.w (%a0)+,%d0-%d3
 andi.w #3,%d3
 beq.s 1b
 andi.w #0x3FF,%d0
 beq.s 1b
 cmpi.w #271,%d0
 bhi.s 1b
 andi.w #0x3FF,%d1
 add.w %d1,%d1
 move.w (%a2,%d1.w),%d1
 bmi.s 6f
7:
 moveq #0,%d3
 move.b %d2,%d3
 move.w %d2,-(%sp)
 moveq #0,%d5
 move.b (%sp)+,%d5
 moveq #15,%d2
 and.w %d5,%d2
 moveq #0,%d4
 move.b (%a6,%d3.w),%d4
 bmi.s 5f
 cmp.b (%a3,%d3.w),%d2
 bne.s 5f
3: add.w %d4,%d4
 move.w %d6,(%a4,%d4.w)
 add.w %d4,%d4
 add.w %d5,%d5
 add.w (%a5,%d5.w),%d4   | atributo segun paleta y volteos
 btst #1,-1(%a0)        | prioridad 1 (reflejos en los espejos de la fase 18): detras de la pared
 bne.s 2f
 andi.w #0x7FFF,%d4
2:
 move.w %d1,(%a1)+
 move.w %d7,(%a1)+
 move.w %d4,(%a1)+
 addi.w #112,%d0
 move.w %d0,(%a1)+
 addq.b #1,%d7
 cmpi.b #65,%d7
 bne.s 1b
9: addq.l #4,%sp
 moveq #0,%d0
 move.b %d7,%d0
 subq.w #1,%d0
 movem.l (%sp)+,%d2-%d7/%a2-%a6
 rts
6: cmpi.w #-1,%d1          | marcador: solo se deja pasar el objeto del recuadro
 beq 1b
 cmpi.w #140,%d0
 bcs 1b
 cmpi.w #176,%d0
 bhi 1b
 andi.w #0x7FFF,%d1
 bra 7b
5: movem.l %d0-%d1/%a0-%a1,-(%sp)
 move.l %d2,-(%sp)
 move.l %d3,-(%sp)
 jsr c_miss
 addq.l #8,%sp
 move.w %d0,%d4
 movem.l (%sp)+,%d0-%d1/%a0-%a1
 tst.w %d4
 bmi 1b
 bra 3b
palhalf: movem.l %d2/%a2-%a3,-(%sp)
 move.l 16(%sp),%a0
 move.l 20(%sp),%a2
 move.w 26(%sp),%d1
 lea SH_PAL,%a1
 lea 0xC00000,%a3
 moveq #0,%d0
 moveq #0,%d2
1: move.w (%a0)+,%d0
 bmi.s 2f
 move.w (%a1,%d0.w),%d0
 lsr.w #1,%d0
 andi.w #0x7FFE,%d0
 move.w (%a2,%d0.w),(%a3)
 dbra %d1,1b
 movem.l (%sp)+,%d2/%a2-%a3
 rts
2: move.w %d2,(%a3)
 dbra %d1,1b
 movem.l (%sp)+,%d2/%a2-%a3
 rts
chconv: move.l 4(%sp),%a1
 move.l 8(%sp),%a0
 move.l %a2,-(%sp)
 lea 0xC00000,%a2
 moveq #0,%d0
 .rept 16
 move.b (%a0)+,%d0
 move.b (%a1,%d0.w),-(%sp)
 move.w (%sp)+,%d1
 move.b (%a0)+,%d0
 move.b (%a1,%d0.w),%d1
 move.w %d1,(%a2)
 .endr
 move.l (%sp)+,%a2
 rts
 .global h_objs,h_col1,h_col0,h_clr16
| recorre los 59 objetos (0E06..1915) y llama a su rutina
h_objs:
 .set K,0
 .rept 59
 move.w 0xFF0E06+K,%d0
 beq.s 1f
 lea 0xFF0E06+K,%a0
 bsr objgo
1:
 .set K,K+0x30
 .endr
 rts
objgo: asl.w #3,%d0
 lea TEXT+0x12f32,%a6
 movea.l (%a6,%d0.w),%a6
 jmp (%a6)
| colisiones contra los 56 objetos 0E96..1915: solo entra en los que tienen la marca
 .macro COLS name,bit,body
\name:
 .set K,0
 .rept 56
 btst #\bit,0xFF0E98+K
 beq.s 1f
 lea 0xFF0E96+K,%a1
 bsr.w \name\()go
1:
 .set K,K+0x30
 .endr
 .endm
 COLS h_col1,1
 rts
h_col1go: jmp TEXT+0x23fa6
 COLS h_col0,0
 jmp TEXT+0x23e96
h_col0go: jmp TEXT+0x23d18
| borra un bloque de 16x16 del fondo (a6 = direccion GVRAM virtual)
h_clr16: movem.l %d0-%d1/%a4-%a5,-(%sp)
 move.l %a6,%a5
 move.w blankw,%d0
 bmi.s 1f
 bsr h_cell
 lea 0x10(%a5),%a5
 move.w blankw,%d0
 bsr h_cell
 lea 0x1FF0(%a5),%a5
 move.w blankw,%d0
 bsr h_cell
 lea 0x10(%a5),%a5
 move.w blankw,%d0
 bsr h_cell
1: movem.l (%sp)+,%d0-%d1/%a4-%a5
 rts
 .global blkcopy
blkcopy: move.l 4(%sp),%a1
 move.l 8(%sp),%a0
 move.l 12(%sp),%d0
 lsr.l #2,%d0
 bra.s 2f
1: move.l (%a0)+,(%a1)+
2: dbra %d0,1b
 rts
 .global recolor
recolor: movem.l %d2-%d3/%a2,-(%sp)
 move.l 16(%sp),%a1
 move.l 20(%sp),%a0
 move.l 24(%sp),%a2
 moveq #0,%d0
 moveq #15,%d1
1: .rept 8
 move.b (%a0)+,%d0
 move.b (%a2,%d0.w),(%a1)+
 .endr
 dbra %d1,1b
 movem.l (%sp)+,%d2-%d3/%a2
 rts

| --- celda de fondo: d0=palabra de mapa, a5=direccion GVRAM virtual. Usa d1,a4 (como el original)
 .global cellw
cellw: move.l %a5,-(%sp)
 move.l %a4,-(%sp)
 move.w 14(%sp),%d0
 move.l 16(%sp),%a5
 bsr h_cell
 move.l (%sp)+,%a4
 move.l (%sp)+,%a5
 rts
 .global cellfix
| celda que se quedo sin tile por falta de memoria: se vuelve a pedir (desplazamiento en las copias de los planos)
cellfix: moveq #0,%d0
 move.w 6(%sp),%d0
 movem.l %d2-%d6/%a0-%a2/%a4,-(%sp)
 move.l %d0,%d2
 lea 0xFF8000,%a0
 move.w (%a0,%d2.l),%d4
 clr.w (%a0,%d2.l)
 bsr.s 1f
 movem.l (%sp)+,%d2-%d6/%a0-%a2/%a4
 rts
1: movem.l %d2-%d6/%a0-%a2,-(%sp)
 bra hc_cel
 .global h_cell
h_cell: movem.l %d2-%d6/%a0-%a2,-(%sp)
 move.l %a5,%d2
 lsr.l #3,%d2
 move.w %d2,%d3
 andi.w #0x7E,%d3
 lsr.l #3,%d2
 andi.w #0x3F80,%d2
 or.w %d3,%d2
 move.w pm0,%d3
 btst #13,%d2
 beq.s 1f
 move.w pm1,%d3
1: tst.w %d3
 bmi 9f
 andi.w #0x1FFF,%d2
 or.w %d3,%d2
 move.w cull,%d3       | filas (de 8 en 8) que la camara nunca ensena: no gastan memoria
 beq.s 1f
 tst.w 0xFF0AA8      | fase 11: al cruzar el porton final la camara sube del todo
 beq.s 1f
 move.w %d2,%d1
 lsr.w #8,%d1
 lsr.w #2,%d1
 btst %d1,%d3
 bne 9f
1: move.w %d0,%d1
 andi.w #0x7FF,%d1
 add.w %d1,%d1
 move.l tabp,%a0
 move.w (%a0,%d1.w),%d4
 andi.w #0xC000,%d0
 or.w %d0,%d4
 tst.w fold
 bne hc_fold
 cmpi.w #13,cursec
 beq hc_duo
 tst.w cursec
 bne.s 3f
 move.w %d4,%d1
 andi.w #0x7FF,%d1
 bne.s 3f
 tst.w pm0
 bmi.s 3f
 move.l %a5,%d1
 btst #19,%d1
 bne 9f
hc_cel:
3: lea 0xFF8000,%a0
 adda.w %d2,%a0
 cmp.w (%a0),%d4
 beq 9f
 move.w %sr,%d6
 ori.w #0x700,%sr
 move.w (%a0),%d3
 move.w %d4,(%a0)
 btst #13,%d3
 beq.s 1f
 andi.w #0xFF,%d3
 beq.s 1f
 add.w %d3,%d3
 lea 0xFF4A00,%a1
 subq.w #1,(%a1,%d3.w)
 bne.s 6f
 subq.w #1,chlive
6: moveq #0,%d3
1:
 lea 0xFFC000,%a1
 lea 0xFFD000,%a2
 andi.w #0x7FF,%d3
 beq.s 1f
 add.w %d3,%d3
 move.w (%a1,%d3.w),%d5
 beq.s 1f
 add.w %d5,%d5
 subq.w #1,(%a2,%d5.w)
 bne.s 1f
 clr.w (%a1,%d3.w)
 lsr.w #1,%d5
 move.w nfree,%d1
 addq.w #1,nfree
 add.w %d1,%d1
 lea 0xFFD800,%a4
 move.w %d5,(%a4,%d1.w)
1: move.w %d4,%d3
 andi.w #0x7FF,%d3
 bne.s 2f
 moveq #0,%d5
 bra.w 5f
2: add.w %d3,%d3
 move.w (%a1,%d3.w),%d5
 bne.s 4f
 move.w nfree,%d1
 bne.s 3f
 addq.w #1,allocfail
 bra.s 5f
3: subq.w #1,%d1
 move.w %d1,nfree
 add.w %d1,%d1
 lea 0xFFD800,%a4
 move.w (%a4,%d1.w),%d5
 move.w %d5,(%a1,%d3.w)
 move.l tilep,%a4         | indice local -> tile global (los repetidos entre fases se comparten)
 moveq #0,%d1
 move.w (%a4,%d3.w),%d1
 lsl.l #5,%d1
 lea T_TLS,%a4
 adda.l %d1,%a4
 moveq #0,%d1
 move.w %d5,%d1
 addi.w #BGBASE,%d1
 lsl.l #5,%d1
 lsl.l #2,%d1
 lsr.w #2,%d1
 ori.w #0x4000,%d1
 swap %d1
 move.l %d1,0xC00004
 lea 0xC00000,%a0
 .rept 8
 move.l (%a4)+,(%a0)
 .endr
 add.w %d5,%d5
 clr.w (%a2,%d5.w)
 lsr.w #1,%d5
4: move.w %d5,%d1
 add.w %d1,%d1
 addq.w #1,(%a2,%d1.w)
5: addi.w #BGBASE,%d5
 move.w %d4,%d1
 andi.w #0x1800,%d1
 lsl.w #2,%d1
 or.w %d1,%d5
 andi.w #0xC000,%d4
 lsr.w #3,%d4
 or.w %d4,%d5
 or.w cprio,%d5
 ori.w #0x4000,%d2
 swap %d2
 move.w #3,%d2
 move.l %d2,0xC00004
 move.w %d5,0xC00000
 move.w %d6,%sr
9: movem.l (%sp)+,%d2-%d6/%a0-%a2
 rts
| fase 14: las dos paginas en el plano B (la 1 se ve donde la 0 esta vacia) porque la maquinaria (BG) ocupa el A.
| Lo escrito en cada pagina se guarda en las filas 32-63 de las copias (A: pagina 0, B: pagina 1)
hc_duo: btst #12,%d2
 bne 9b
 lea 0xFF9000,%a0
 move.w %d2,%d1
 andi.w #0xFFF,%d1
 adda.w %d1,%a0
 move.l %a5,%d1
 btst #19,%d1
 beq.s 1f
 move.w %d4,0x2000(%a0)
 move.w (%a0),%d1
 andi.w #0x7FF,%d1
 bne 9b
 bra hc_cel
1: move.w %d4,(%a0)
 move.w %d4,%d1
 andi.w #0x7FF,%d1
 bne hc_cel
 move.w 0x2000(%a0),%d4
 bra hc_cel

| --- fold4(s, m, fx, fila, dx, dj, mitad, vb): bloque de 4x4 celdas de la capa fundida (fases 1 y 3). Lo mismo que foldblk (eng.c)
 .equ FS,44+4
 .equ FM,FS+4
 .equ FFX,FM+4+2
 .equ FROW,FM+8
 .equ FDX,FROW+4+2
 .equ FDJ,FROW+8+2
 .equ FHALF,FROW+12+2
 .equ FVB,FROW+16
 .global fold4
fold4: movem.l %d2-%d7/%a2-%a6,-(%sp)
 move.l FS(%sp),%a0
 move.l FM(%sp),%a1
 move.w FFX(%sp),%d6
 move.w foldbw,%d5
 move.l FVB(%sp),%d4
 moveq #0,%d0
 move.w cursec,%d0
 lsl.w #5,%d0
 lea T_LNW,%a6
 adda.w %d0,%a6
 move.w FROW+2(%sp),FROW(%sp)
 tst.w FHALF(%sp)
 bne fb2
fb1:
 lea 0xFF4300,%a2
 lea 0xFF4800,%a3
 lea 0xFF4A00,%a4
 lea 0xFF3C00,%a5
 moveq #3,%d7
fr1: swap %d7
 move.w #3,%d7
 move.w %sr,-(%sp)
 ori.w #0x700,%sr
fc1: move.w (%a1),%d0
 adda.w FDX+2(%sp),%a1
 eor.w %d6,%d0
 cmp.w 4096(%a0),%d0
 beq fs1
 move.w %d0,%d1
 andi.w #0xFFF,%d1
 cmp.w %d5,%d1
 beq fv1
 move.w %d1,%d3
 lsr.w #2,%d3
 andi.w #0xFF,%d3
 moveq #0,%d2
 move.b (%a2,%d3.w),%d2
 beq fm1
1: move.w %d2,%d3
 add.w %d3,%d3
 cmp.w (%a3,%d3.w),%d1
 beq.s 1f
 move.b (%a5,%d2.w),%d2
 bne.s 1b
 bra fm1
1: move.w %d0,4096(%a0)
fd1: move.w (%a0),%d3
 beq.s 2f
 btst #13,%d3
 beq fs1
2: move.w %d0,%d1
 andi.w #0xCF00,%d1
 ori.w #0x2000,%d1
 or.b %d2,%d1
 cmp.w %d1,%d3
 beq fs1
 move.w %d1,(%a0)
 add.w %d2,%d2
 tst.w (%a4,%d2.w)
 bne.s 2f
 addq.w #1,chlive
2: addq.w #1,(%a4,%d2.w)
 andi.w #0xFF,%d3
 beq.s 2f
 add.w %d3,%d3
 subq.w #1,(%a4,%d3.w)
 bne.s 2f
 subq.w #1,chlive
2: move.w %d0,%d3
 lsr.w #7,%d3
 andi.w #0x1E,%d3
 lsr.w #1,%d2
 add.w (%a6,%d3.w),%d2
 andi.w #0xC000,%d0
 lsr.w #3,%d0
 or.w %d0,%d2
 move.l %d4,0xC00004
 move.w %d2,0xC00000
 bra fs1
fv1: tst.w 4096(%a0)
 beq fs1
 clr.w 4096(%a0)
 move.w 12288(%a0),%d0
 beq.s fe1
 move.w %d0,%d1
 andi.w #0xFFF,%d1
 move.w %d1,%d3
 lsr.w #2,%d3
 andi.w #0xFF,%d3
 moveq #0,%d2
 move.b (%a2,%d3.w),%d2
 beq.s fg1
1: move.w %d2,%d3
 add.w %d3,%d3
 cmp.w (%a3,%d3.w),%d1
 beq fd1
 move.b (%a5,%d2.w),%d2
 bne.s 1b
fg1: tst.w (%a0)
 beq.s 1f
 btst #5,(%a0)
 beq.s fs1
1: movem.l %a0-%a1,-(%sp)
 move.l %d0,-(%sp)
 move.l %a0,-(%sp)
 jsr foldl
 addq.l #8,%sp
 movem.l (%sp)+,%a0-%a1
 bra.s fs1
fe1: move.w (%a0),%d3
 beq.s fs1
 btst #13,%d3
 beq.s fs1
 clr.w (%a0)
 andi.w #0xFF,%d3
 beq.s 2f
 add.w %d3,%d3
 subq.w #1,(%a4,%d3.w)
 bne.s 2f
 subq.w #1,chlive
2: move.l %d4,0xC00004
 move.w #480,0xC00000
fs1: addq.l #2,%a0
 addi.l #0x20000,%d4
 dbra %d7,fc1
 move.w (%sp)+,%sr
 lea 120(%a0),%a0
 addi.l #0x800000-0x80000,%d4
 adda.w FDJ(%sp),%a1
 addi.l #0x10000,FROW(%sp)
 btst #5,FROW+1(%sp)
 beq.s 1f
 bclr #5,FROW+1(%sp)
 lea -4096(%a0),%a0
 subi.l #0x10000000,%d4
1: swap %d7
 dbra %d7,fr1
 movem.l (%sp)+,%d2-%d7/%a2-%a6
 rts
fm1: movem.l %a0-%a1,-(%sp)      | no esta en la cache: lo hace la version en C
 move.w %d0,-(%sp)
 clr.w -(%sp)
 pea 0
 move.l %a0,-(%sp)
 jsr foldm
 lea 12(%sp),%sp
 movem.l (%sp)+,%a0-%a1
 move.w foldbw,%d5
 bra fs1
fb2:
 lea 0xFF4300,%a2
 lea 0xFF4800,%a3
 lea 0xFF4A00,%a4
 lea 0xFF3C00,%a5
 moveq #3,%d7
fr2: swap %d7
 move.w #3,%d7
 move.w %sr,-(%sp)
 ori.w #0x700,%sr
fc2: move.w (%a1),%d0
 adda.w FDX+2(%sp),%a1
 eor.w %d6,%d0
 cmp.w 12288(%a0),%d0
 beq fs2
 move.w %d0,%d1
 andi.w #0xFFF,%d1
 cmp.w %d5,%d1
 beq fv2
 move.w %d1,%d3
 lsr.w #2,%d3
 andi.w #0xFF,%d3
 moveq #0,%d2
 move.b (%a2,%d3.w),%d2
 beq fm2
1: move.w %d2,%d3
 add.w %d3,%d3
 cmp.w (%a3,%d3.w),%d1
 beq.s 1f
 move.b (%a5,%d2.w),%d2
 bne.s 1b
 bra fm2
1: move.w %d0,12288(%a0)
 tst.w 4096(%a0)
 bne fs2
fd2: move.w (%a0),%d3
 beq.s 2f
 btst #13,%d3
 beq fs2
2: move.w %d0,%d1
 andi.w #0xCF00,%d1
 ori.w #0x2000,%d1
 or.b %d2,%d1
 cmp.w %d1,%d3
 beq fs2
 move.w %d1,(%a0)
 add.w %d2,%d2
 tst.w (%a4,%d2.w)
 bne.s 2f
 addq.w #1,chlive
2: addq.w #1,(%a4,%d2.w)
 andi.w #0xFF,%d3
 beq.s 2f
 add.w %d3,%d3
 subq.w #1,(%a4,%d3.w)
 bne.s 2f
 subq.w #1,chlive
2: move.w %d0,%d3
 lsr.w #7,%d3
 andi.w #0x1E,%d3
 lsr.w #1,%d2
 add.w (%a6,%d3.w),%d2
 andi.w #0xC000,%d0
 lsr.w #3,%d0
 or.w %d0,%d2
 move.l %d4,0xC00004
 move.w %d2,0xC00000
 bra fs2
fv2: tst.w 12288(%a0)
 beq fs2
 clr.w 12288(%a0)
 tst.w 4096(%a0)
 bne.s fs2
fe2: move.w (%a0),%d3
 beq.s fs2
 btst #13,%d3
 beq.s fs2
 clr.w (%a0)
 andi.w #0xFF,%d3
 beq.s 2f
 add.w %d3,%d3
 subq.w #1,(%a4,%d3.w)
 bne.s 2f
 subq.w #1,chlive
2: move.l %d4,0xC00004
 move.w #480,0xC00000
fs2: addq.l #2,%a0
 addi.l #0x20000,%d4
 dbra %d7,fc2
 move.w (%sp)+,%sr
 lea 120(%a0),%a0
 addi.l #0x800000-0x80000,%d4
 adda.w FDJ(%sp),%a1
 addi.l #0x10000,FROW(%sp)
 btst #5,FROW+1(%sp)
 beq.s 1f
 bclr #5,FROW+1(%sp)
 lea -4096(%a0),%a0
 subi.l #0x10000000,%d4
1: swap %d7
 dbra %d7,fr2
 movem.l (%sp)+,%d2-%d7/%a2-%a6
 rts
fm2: movem.l %a0-%a1,-(%sp)      | no esta en la cache: lo hace la version en C
 move.w %d0,-(%sp)
 clr.w -(%sp)
 pea 32
 move.l %a0,-(%sp)
 jsr foldm
 lea 12(%sp),%sp
 movem.l (%sp)+,%a0-%a1
 move.w foldbw,%d5
 bra fs2
hc_fold: move.w %d4,%d1  | capa fundida: donde no hay escalera se ve el BG
 andi.w #0x7FF,%d1
 bne hc_cel
 btst #13,%d2
 bne hc_cel
 moveq #0,%d1
 move.w %d2,%d1
 move.l %d1,-(%sp)
 jsr c_fold
 addq.l #4,%sp
 bra 9b

| --- traduce a6 (virtual) a puntero ROM; conserva todo lo demas
 .global x6
x6: movem.l %d0/%a0,-(%sp)
 move.l %a6,%d0
 andi.l #0xFFFFFF,%d0
 cmpi.l #0x600000,%d0
 bcs.s 1f
 cmpi.l #0x680000,%d0
 bcs.s 2f
1: movem.l %d1/%a1,-(%sp)   | tabla en RAM principal (cargada de disco) o ya en ROM
 move.l %d0,-(%sp)
 jsr c_x
 addq.l #4,%sp
 move.l %d0,%a6
 movem.l (%sp)+,%d1/%a1
 movem.l (%sp)+,%d0/%a0
 rts
2:
 andi.l #0x7FFFF,%d0
 lsr.l #8,%d0
 lsr.l #1,%d0
 andi.w #0x3FC,%d0
 lea 0xFF3800,%a0
 move.l (%a0,%d0.w),%a0
 move.l %a6,%d0
 andi.w #0x7FF,%d0
 lea (%a0,%d0.w),%a6
 movem.l (%sp)+,%d0/%a0
 rts
 .global h_xl1
h_xl1: lea (%a1,%d3.l),%a6
 lea 0x610000,%a3
 bra x6
 .global h_blk
h_blk: move.l %a6,-(%sp)
 bsr x6
 moveq #3,%d1
 move.w %d1,-(%sp)
1: .rept 3
 move.w (%a6)+,%d0
 bsr h_cell
 lea 0x10(%a5),%a5
 .endr
 move.w (%a6)+,%d0
 bsr h_cell
 lea 0x1FD0(%a5),%a5
 subq.w #1,(%sp)
 bpl.s 1b
 addq.l #2,%sp
 move.l (%sp)+,%a6
 lea 32(%a6),%a6
 rts
| --- lectura de colision con parches dinamicos
 .macro COL name,reg
 .global \name
\name: movem.l %d0-%d1/%a0,-(%sp)   | del original solo cambia el byte bajo de d0
 lea (%a6,\reg\().l),%a0
 move.l %a0,%d0
 move.l %d0,colad
 move.w #0x7FF,%d1
 and.w %d0,%d1
 andi.l #0x7FFFF,%d0
 lsr.l #8,%d0
 lsr.w #1,%d0
 andi.w #0x3FC,%d0
 move.w %d0,%a0
 adda.l #0xFF3800,%a0
 move.l (%a0),%d0
 bmi.s 4f                | trozo con parches dinamicos
1: movea.l %d0,%a0
 move.b (%a0,%d1.w),3(%sp)
2: movem.l (%sp)+,%d0-%d1/%a0
 andi.b #0x38,%d0
 rts
4: movem.l %d1-%d2/%a1,-(%sp)
 move.l colad,%d1
 move.w %d1,%d2
 swap %d1
 lsr.w #2,%d1
 roxr.w #1,%d2
 bsr ovfind
 beq.s 5f
 move.b 2(%a1),%d0
 movem.l (%sp)+,%d1-%d2/%a1
 move.b %d0,3(%sp)
 bra.s 2b
5: movem.l (%sp)+,%d1-%d2/%a1
 bra.s 1b
 .endm
 COL h_colA,%d0
 COL h_colB,%d6
| busca clave d2 (offset>>1, !=0) en tabla hash; a1=entrada; Z=1 si vacia
ovfind: move.w %d2,%d1
 lsr.w #7,%d1
 add.w %d2,%d1
 andi.w #0xFF,%d1
1: lsl.w #2,%d1
 lea 0xFF4400,%a1
 adda.w %d1,%a1
 tst.w (%a1)
 beq.s 3f
 cmp.w (%a1),%d2
 beq.s 2f
 lsr.w #2,%d1
 addq.b #1,%d1
 bra.s 1b
2: tst.w (%a1)
3: rts
| traps 5/6/7: or.w/and.w/move.w d1,(d8,a6,d0.l)
 .macro OVT name,op
\name: movem.l %d0-%d3/%a0-%a1,-(%sp)
 move.l 26(%sp),%a0
 move.w (%a0)+,%d2
 move.l %a0,26(%sp)
 ext.w %d2
 move.l (%sp),%d0
 lea (%a6,%d0.l),%a0
 adda.w %d2,%a0
 move.l %a0,%d1
 move.w %d1,%d2
 swap %d1
 lsr.w #2,%d1
 roxr.w #1,%d2
 bsr ovfind
 bne.s 1f
 cmpi.w #200,ovn
 bcc.s 2f
 move.w %d2,(%a1)
 addq.w #1,ovn
 exg %a0,%a6
 bsr x6
 move.w (%a6),2(%a1)
 exg %a0,%a6
 move.l %a0,%d1         | marca el trozo de 2 KB
 andi.l #0x7FFFF,%d1
 lsr.l #8,%d1
 lsr.l #1,%d1
 andi.w #0x3FC,%d1
 move.l %a0,-(%sp)
 lea 0xFF3800,%a0
 bset #7,(%a0,%d1.w)
 move.l (%sp)+,%a0
1: move.w 6(%sp),%d1
 \op %d1,2(%a1)
2: movem.l (%sp)+,%d0-%d3/%a0-%a1
 rte
 .endm
 OVT t_or,or.w
 OVT t_and,and.w
 OVT t_mov,move.w

| --- interrupciones
v_blank: movem.l %d0-%d7/%a0-%a6,-(%sp)
 tst.w 0xC00004
 addq.w #1,vcnt
 jsr TEXT+0x18da
 jsr c_flush
 jsr s_frame
 addq.w #1,hambre
 tst.w 0xFF0CD4
 bne.s 3f
 clr.w hambre
3: tst.w 0xFF0CAE
 bne.s 1f
 cmpi.w #30,hambre
 bcs.s 3f
 move.w #26,hambre    | un cuadro entero para el bucle principal
 bra.s 2f
3: jsr c_tick
 bsr readpad
 movem.l (%sp)+,%d0-%d7/%a0-%a6
 jmp TEXT+0x1814
1: addq.w #1,lagcnt
 cmpi.w #2,pend
 bcc.s 2f
 addq.w #1,pend
2:
 movem.l (%sp)+,%d0-%d7/%a0-%a6
 movem.l %d0/%a0-%a1,-(%sp)
 jmp TEXT+0x17dc
v_rte: rte
| --- linea 191 de la fase 6: de ahi abajo la paleta tenida de agua
v_hbl: cmpi.b #188,0xC00008
 bcs.s 1f
 cmpi.b #221,0xC00008
 bhi.s 1f
 movem.l %d0/%a0-%a1,-(%sp)
 lea 0xC00000,%a1
 lea PT,%a0
 move.l #0xC0000000,4(%a1)
 moveq #7,%d0
2: move.l (%a0)+,(%a1)
 move.l (%a0)+,(%a1)
 move.l (%a0)+,(%a1)
 move.l (%a0)+,(%a1)
 dbra %d0,2b
 movem.l (%sp)+,%d0/%a0-%a1
1: rte
| --- palagua(ref,T_RGB,destino,agua): 32 colores a RAM, normales y a medias con el agua (destino+128)
 .global palagua
palagua: movem.l %d2-%d4/%a2-%a3,-(%sp)
 move.l 24(%sp),%a0
 move.l 28(%sp),%a2
 move.l 32(%sp),%a3
 move.w 38(%sp),%d3
 lea SH_PAL,%a1
 moveq #0,%d0
 moveq #31,%d1
 move.w #0xEEE,%d4
1: moveq #0,%d2
 move.w (%a0)+,%d0
 bmi.s 2f
 move.w (%a1,%d0.w),%d0
 lsr.w #1,%d0
 andi.w #0x7FFE,%d0
 move.w (%a2,%d0.w),%d2
2: move.w %d2,(%a3)+
 add.w %d3,%d2
 lsr.w #1,%d2
 and.w %d4,%d2
 move.w %d2,126(%a3)
 dbra %d1,1b
 movem.l (%sp)+,%d2-%d4/%a2-%a3
 rts
| --- evento de la fase 6: empieza la subida en balsa
h_dra: jsr c_dra
 jmp TEXT+0xe10
 .global v_hbl,h_dra
readpad: lea 0xA10003,%a0
 move.b #0x40,(%a0)
 nop
 nop
 move.b (%a0),%d0
 move.b #0,(%a0)
 nop
 nop
 nop
 move.b (%a0),%d1
 move.b #0x40,(%a0)
 move.w #0x10F,%d2
 move.b %d0,%d2
 andi.b #0x0F,%d2
 btst #4,%d0
 beq.s 1f
 bset #5,%d2
1: btst #5,%d0
 beq.s 1f
 bset #6,%d2
1: btst #4,%d1
 bne.s 1f
 bclr #5,%d2
1: ori.b #0x90,%d2
 btst #5,%d1
 seq %d3
 move.b startp+1,%d1
 not.b %d1
 and.b %d3,%d1
 move.b %d1,startp
 move.b %d3,startp+1
 move.b %d2,padstate+1
 rts
t_line_f: addq.l #2,2(%sp)
 moveq #-1,%d0
 rte
t_snd: move.w %d0,lastsnd
 jmp K_TRAP
t_snd3: jmp K_TRAP3
 .global t_snd3,h_fm,h_fm2,h_song,s_kinit,s_ticks,s_push,s_ops
h_fm: move.w %d0,-(%sp)
 move.l %a0,-(%sp)
 clr.w %d0
 move.b %d1,%d0
 lea 0xFFFFFB00,%a0
 adda.w %d0,%a0
 cmp.b (%a0),%d2
 bne.s 2f
 cmpi.b #0x20,%d0
 bcs.s 2f
 cmpi.b #0xA5,%d2
 bne.s 1f
2: move.b %d2,(%a0)
 movea.w rqp,%a0
 cmpa.w #0xFA40,%a0
 bcc.s 1f
 move.b %d1,(%a0)+
 move.b %d2,(%a0)+
 move.w %a0,rqp
1: movea.l (%sp)+,%a0
 move.w (%sp)+,%d0
 rts
h_fm2: move.w %d2,-(%sp)
 move.b (%a1)+,%d2
 bsr h_fm
 move.w (%sp)+,%d2
 rts
s_play: move.l 4(%sp),%d0
 trap #0
 rts
readpad_c: movem.l %d2-%d3,-(%sp)
 bsr readpad
 movem.l (%sp)+,%d2-%d3
 rts
 .global s_play,readpad_c
h_song: cmpi.b #0x16,%d0
 bls.s 1f
 addq.l #4,%sp
 jmp K_207A
1: movem.l %d0/%a0,-(%sp)
 andi.w #0xFF,%d0
 lsl.w #3,%d0
 lea T_CHM,%a0
 adda.w %d0,%a0
 move.l %a0,chm
 st schg
 lea 0xFFFFFB00,%a0
 moveq #63,%d0
2: move.l #0xA5A5A5A5,(%a0)+
 dbra %d0,2b
 movem.l (%sp)+,%d0/%a0
 rts
 .global h_trk
h_trk: btst #4,0x15c(%a2)
 bne 8f
 tst.b 0xb44(%a2)
 bne 8f
1: tst.b 1(%a0)
 beq.s 7f
 cmpi.w #1,0x12(%a0)
 beq.s 6f
 cmpi.b #5,%d7
 bcs.s 2f
 tst.b 0x461(%a0)
 bne.s 6f
 tst.b 0x1d(%a0)
 bmi.s 6f
2: move.b 0x1c(%a0),%d0
 btst #0,%d0
 bne.s 5f
 move.b 0x18(%a0),%d0
 or.b 0x4e(%a0),%d0
 or.b 0x26(%a0),%d0
 bne.s 6f
 move.b 0x1e(%a0),%d0
 btst #1,%d0
 bne.s 6f
 tst.b %d0
 bpl.s 5f
 cmpi.w #1,0x28(%a0)
 beq.s 6f
 subq.w #1,0x28(%a0)
5: subq.w #1,0x12(%a0)
7: lea 0xa0(%a0),%a0
 addq.b #1,%d7
 cmpi.b #8,%d7
 bne.s 1b
 rts
6: jsr KMD+0x2db4
 lea 0xa0(%a0),%a0
 addq.b #1,%d7
 cmpi.b #8,%d7
 bne 1b
 rts
8: tst.b 1(%a0)
 beq.s 9f
 jsr KMD+0x2db4
9: lea 0xa0(%a0),%a0
 addq.b #1,%d7
 cmpi.b #8,%d7
 bne.s 8b
 rts
s_kinit: movem.l %d2-%d7/%a2-%a6,-(%sp)
 jsr K_INIT
 movem.l (%sp)+,%d2-%d7/%a2-%a6
 rts
| s_ticks(n): n ticks del controlador
s_ticks: movem.l %d2-%d7/%a2-%a6,-(%sp)
 move.w 50(%sp),%d0
1: move.w %d0,-(%sp)
 lea KB2,%a2
 jsr K_TICK
 move.w (%sp)+,%d0
 subq.w #1,%d0
 bne.s 1b
 movem.l (%sp)+,%d2-%d7/%a2-%a6
 rts
| s_push(st,n,w): copia n ternas al anillo del Z80 desde la posicion w; devuelve w
s_push: movem.l %a2-%a3,-(%sp)
 move.l 12(%sp),%a0
 move.w 18(%sp),%d1
 moveq #0,%d0
 move.b 23(%sp),%d0
 lea 0xA01000,%a1
 lea 0xA01100,%a2
 lea 0xA01200,%a3
 subq.w #1,%d1
1: move.b (%a0)+,(%a1,%d0.w)
 move.b (%a0)+,(%a2,%d0.w)
 move.b (%a0)+,(%a3,%d0.w)
 addq.b #1,%d0
 dbra %d1,1b
 movem.l (%sp)+,%a2-%a3
 rts
| s_ops(q,n,st,chm): traduce registros de operador de voces FM; para en el primero que no lo sea o tras n. Devuelve cuantos
s_ops: movem.l %d2-%d5/%a2-%a6,-(%sp)
 move.l 40(%sp),%a0
 move.w 46(%sp),%d5
 move.l 48(%sp),%a1
 move.l 52(%sp),%a2
 lea OPREG,%a3
 lea OPMSK,%a4
 lea VPT(%pc),%a5
 moveq #0,%d0
 bra 2f
1: move.b (%a0)+,%d0
 cmpi.b #0x40,%d0
 bcs 5f
 moveq #7,%d2
 and.b %d0,%d2
 move.b (%a2,%d2.w),%d2
 cmpi.b #5,%d2
 bcc 8f
 move.b (%a0)+,%d1
 move.b (%a5,%d2.w),(%a1)+
 move.b 5(%a5,%d2.w),%d3
 add.b (%a3,%d0.w),%d3
 move.b %d3,(%a1)+
 and.b (%a4,%d0.w),%d1
 move.b %d1,(%a1)+
2: dbra %d5,1b
 moveq #0,%d5
 bra.s 4f
3: addq.w #1,%d5
4: move.w 46(%sp),%d0
 sub.w %d5,%d0
 move.l %a1,s_out
 movem.l (%sp)+,%d2-%d5/%a2-%a6
 rts
5: cmpi.b #0x30,%d0     | KF: se guarda para la siguiente nota
 bcs.s 6f
 cmpi.b #0x38,%d0
 bcc 3b
 bsr 9f
 move.b (%a0)+,2(%a6)
 bra 2b
6: cmpi.b #0x28,%d0     | KC: nota
 bcs 7f
 bsr 9f
 moveq #0,%d2
 move.b %d0,%d2
 andi.w #7,%d2
 move.b (%a2,%d2.w),%d2
 cmpi.b #5,%d2
 bcc 3b
 moveq #0,%d1
 move.b (%a0)+,%d1
 move.b %d1,1(%a6)
 moveq #15,%d3
 and.b %d1,%d3
 move.b NIDX(%pc,%d3.w),%d3
 lsl.w #6,%d3
 moveq #0,%d4
 move.b 2(%a6),%d4
 lsr.b #2,%d4
 add.w %d4,%d3
 add.w %d3,%d3
 lea T_FN,%a6
 move.w (%a6,%d3.w),%d3
 move.b (%a5,%d2.w),%d4
 move.b 5(%a5,%d2.w),%d2
 andi.b #0x70,%d1
 lsr.b #1,%d1
 move.b %d4,(%a1)+
 addi.b #0xA4,%d2
 move.b %d2,(%a1)+
 move.w %d3,-(%sp)
 or.b (%sp)+,%d1
 move.b %d1,(%a1)+
 move.b %d4,(%a1)+
 subq.b #4,%d2
 move.b %d2,(%a1)+
 move.b %d3,(%a1)+
 bra 2b
NIDX: .byte 0,1,2,3,3,4,5,6,6,7,8,9,9,10,11,11
8: cmpi.b #0x60,%d0     | operador de una voz del PSG: solo interesan volumen y caida
 bcs.s 8f
 cmpi.b #0x80,%d0
 bcs.s 0f
 cmpi.b #0xA0,%d0
 bcs.s 8f
 moveq #0x18,%d2
 and.b %d0,%d2
 cmpi.b #0x18,%d2
 beq 3b
8: addq.l #1,%a0
 bra 2b
0: bsr.s 9f
 moveq #0x18,%d2
 and.b %d0,%d2
 lsr.b #3,%d2
 moveq #0x7f,%d1
 and.b (%a0)+,%d1
 move.b %d1,6(%a6,%d2.w)
 bra 2b
7: cmpi.b #8,%d0        | tecla
 bne 3b
 moveq #7,%d2
 and.b (%a0),%d2
 move.b (%a2,%d2.w),%d2
 cmpi.b #5,%d2
 bcc 3b
 moveq #0x78,%d1
 and.b (%a0)+,%d1
 add.b %d1,%d1
 clr.b (%a1)+
 move.b #0x28,(%a1)+
 or.b VKEY(%pc,%d2.w),%d1
 move.b %d1,(%a1)+
 bra 2b
9: moveq #7,%d2         | a6 = &SH[canal] (12 bytes)
 and.w %d0,%d2
 add.w %d2,%d2
 add.w %d2,%d2
 lea 0xFFFFF6C0,%a6
 adda.w %d2,%a6
 add.w %d2,%d2
 adda.w %d2,%a6
 rts
VKEY: .byte 0,1,2,4,5,0
VPT: .byte 0,0,0,2,2, 0,1,2,0,1
 .balign 2
OPREG: .fill 64,1,0
 .irp t,0x30,0x40,0x50,0x60,0x70,0x80
 .irp s,0,4,8,12
 .fill 8,1,\t+\s
 .endr
 .endr
OPMSK: .fill 64,1,0
 .irp m,0x7f,0x7f,0xdf,0x1f,0x1f,0xff
 .fill 32,1,\m
 .endr
t_zero: moveq #0,%d0
 rte
 .global io_ret0,io_joy,io_two
io_ret0: moveq #0,%d0
 rts
io_two: moveq #2,%d0
 rts
io_joy: tst.w %d1
 bne.s 1f
 moveq #0,%d0
 move.b padstate+1,%d0
 rts
1: move.w #0xFF,%d0
 rts
 .global t_err
t_err: move.w #0x2700,%sr
 move.l %sp,0xFF2DF8
 move.w #0xDEAD,0xFF2DFC
1: bra.s 1b
 .global v_blank,v_rte,t_line_f,t_snd,t_zero,t_or,t_and,t_mov

 .macro BV n,a,s
 .global \n
 .equ \n,\a
 .endm
 BV curfile,0xFF2D80
 BV nfree,0xFF2D82
 BV frame,0xFF2D84
 BV npq,0xFF2D86
 BV satready,0xFF2D88
 BV nsat,0xFF2D8A
 BV cursec,0xFF2D8C
 BV ovn,0xFF2D8E
 BV allocfail,0xFF2D90
 BV lastsnd,0xFF2D92
 BV padstate,0xFF2D94
 BV sprdrop,0xFF2D96
 BV boxmode,0xFF2D98
 BV tmpbind,0xFF2D9A
 BV vcnt,0xFF2D9E
 BV lagcnt,0xFF2DA0
 BV startp,0xFF2DA2
 BV tabp,0xFF2DA4
 BV tilep,0xFF2DA8
 BV pm0,0xFF2DAC
 BV pm1,0xFF2DAE
 BV bgt,0xFF2DB0
 BV scA,0xFF2DB2
 BV scB,0xFF2DB3
 BV bgon,0xFF2DB4
 BV txton,0xFF2DB5
 BV chlive,0xFF2DB6
 BV chclk,0xFF2DB8
 BV spclk,0xFF2DBA
 BV s_out,0xFFF6BC
 BV dispcnt,0xFF2DC0
 BV chbud,0xFF2DC2
 BV vcn,0xFF2DC4
 BV blankw,0xFF2DC6
 BV colad,0xFF2DC8
 BV cull,0xFF2DCC
 BV cprio,0xFF2DCE
 BV fold,0xFF2DD0
 BV foldbw,0xFF2DD2
 BV fqh,0xFF2DD4
 BV tmp2,0xFF2DD8
 BV tmp3,0xFF2D30
 BV xclr,0xFF2DDC
 BV vant,0xFF2DDE
 BV mezn,0xFF2DE4
 BV fixpos,0xFF2DE6
 BV fixaf,0xFF2DE8
 BV stant,0xFF2DEA
 BV hambre,0xFF2DEC
 BV redib,0xFF2DFE
 BV fqt,0xFF2DD6
 BV dra,0xFF2F00
 BV PN,0xFF2E00
 BV PT,0xFF2E80
 BV pend,0xFF2DBC
 BV rqp,0xFFF6B0
 BV chm,0xFFF6B2
 BV sacc,0xFFF6B6
 BV swr,0xFFF6B8
 BV schg,0xFFF6B9
 BV nst,0xFFF6BA
 BV mbind,0xFF2F40
 BV pqd,0xFF2F80

| copo de nieve nuevo (fase 9): d1=x, d2=y
 .global h_nieve
h_nieve: move.w 0xFF2D36,%d0
 addq.w #4,%d0
 andi.w #0xFC,%d0
 move.w %d0,0xFF2D36
 lea PN,%a6
 move.b #16,(%a6,%d0.w)
 move.b %d1,1(%a6,%d0.w)
 move.b %d2,2(%a6,%d0.w)
 move.w %d0,%d1
 lsr.w #2,%d1
 andi.w #3,%d1
 addq.w #1,%d1
 move.b %d1,3(%a6,%d0.w)
 rts
