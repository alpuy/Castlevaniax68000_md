; controlador Z80: cola FM (anillo de 3 paginas) + DAC a 10.65 kHz
RP: equ 0x1000
RR: equ 0x1100
RV: equ 0x1200
WR: equ 0x1300
RD: equ 0x1301
CMD: equ 0x1302
BKL: equ 0x1303
BKH: equ 0x1304
ADR: equ 0x1306
LEN: equ 0x1308
SPD: equ 0x130a
 org 0
 di
 im 1
 ld sp,0x1ff0
 exx
 ld c,0
 exx
 ld hl,0x4000
idle: ld a,(CMD)
 or a
 jr nz,start
 exx
 ld a,(WR)
 cp c
 jr z,inone
 call fm
inone: exx
 jr idle
fm: ld l,c
 ld h,0x10
 ld a,(hl)
 ld e,a
 ld d,0x40
 inc h
 ld a,(hl)
 ld (de),a
 inc h
 inc e
 ld a,(hl)
 ld (de),a
 inc c
 ld a,c
 ld (RD),a
 ret
start: xor a
 ld (CMD),a
 ld de,(ADR)
 ld bc,(LEN)
 ld a,(SPD)
 ld (pcd+1),a
 call setbk
 jr play
setbk: push hl
 push bc
 ld hl,0x6000
 ld a,(BKL)
 ld b,8
sb1: ld (hl),a
 rrca
 djnz sb1
 ld a,(BKH)
 ld (hl),a
 pop bc
 pop hl
 ret
newbk: ld a,(BKL)
 inc a
 ld (BKL),a
 jr nz,nb1
 ld a,(BKH)
 inc a
 ld (BKH),a
nb1: call setbk
 ld d,0x80
 jr nbret
stop: ld (hl),0x2a
 inc l
 ld (hl),0x80
 dec l
 jr idle
; 336 ciclos por muestra
play: ld a,(de)
 ld (hl),0x2a
 inc l
 ld (hl),a
 dec l
 inc de
 ld a,d
 or a
 jr z,newbk
nbret: dec bc
 ld a,b
 or c
 jr z,stop
 exx
 ld a,(WR)
 cp c
 jr z,pno
 call fm
 exx
 nop
 nop
 nop
 nop
 jr pcom
pno: exx
 ld a,9
pn1: dec a
 jr nz,pn1
pcom: ld a,(CMD)
 or a
 jr nz,start
pcd: ld a,3
pd: dec a
 jr nz,pd
 jp play
