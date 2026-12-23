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
 CW h_build,c_build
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
 jmp c_tick
 .global h_rts
h_rts: rts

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
 move.w %d0,%d1
 andi.w #0x7FF,%d1
 add.w %d1,%d1
 move.l tabp,%a0
 move.w (%a0,%d1.w),%d4
 andi.w #0xC000,%d0
 or.w %d0,%d4
 tst.w cursec
 bne.s 3f
 cmpi.w #590,0xFF1930
 bcc.s 4f
 move.w %d2,%d1
 andi.w #0x1F80,%d1
 cmpi.w #0xD80,%d1
 bcs.s 4f
 moveq #0,%d4
4: move.w %d4,%d1
 andi.w #0x7FF,%d1
 bne.s 3f
 tst.w pm0
 bmi.s 3f
 move.l %a5,%d1
 btst #19,%d1
 bne 9f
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
 moveq #0,%d3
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
 bra.s 5f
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
 moveq #0,%d1
 move.w %d3,%d1
 lsl.l #4,%d1
 move.l tilep,%a4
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
 ori.w #0x4000,%d2
 swap %d2
 move.w #3,%d2
 move.l %d2,0xC00004
 move.w %d5,0xC00000
 move.w %d6,%sr
9: movem.l (%sp)+,%d2-%d6/%a0-%a2
 rts

| --- traduce a6 (virtual) a puntero ROM; conserva todo lo demas
 .global x6
x6: movem.l %d0/%a0,-(%sp)
 move.l %a6,%d0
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
\name: movem.l %d1-%d2/%a0-%a1,-(%sp)
 lea (%a6,\reg\().l),%a0
 move.l %a0,%d1
 tst.w ovn
 beq.s 1f
 move.w %d1,%d2
 swap %d1
 lsr.w #2,%d1
 roxr.w #1,%d2
 bsr ovfind
 beq.s 1f
 move.w 2(%a1),%d0
 lsr.w #8,%d0
 bra.s 2f
1: lea (%a6,\reg\().l),%a0
 move.l %a0,%d1
 andi.l #0x7FFFF,%d1
 move.w %d1,%d2
 andi.w #0x7FF,%d2
 lsr.l #8,%d1
 lsr.l #1,%d1
 andi.w #0x3FC,%d1
 lea 0xFF3800,%a0
 move.l (%a0,%d1.w),%a0
 move.b (%a0,%d2.w),%d0
2: movem.l (%sp)+,%d1-%d2/%a0-%a1
 andi.b #0x38,%d0
 rts
 .endm
 COL h_colA,%d0
 COL h_colB,%d6
| busca clave d2 (offset>>1, !=0) en tabla hash; a1=entrada; Z=1 si vacia
ovfind: move.w %d2,%d1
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
 tst.w 0xFF0CAE
 bne.s 1f
 jsr c_tick
 bsr readpad
 movem.l (%sp)+,%d0-%d7/%a0-%a6
 jmp TEXT+0x1814
1: addq.w #1,lagcnt
 movem.l (%sp)+,%d0-%d7/%a0-%a6
 movem.l %d0/%a0-%a1,-(%sp)
 jmp TEXT+0x17dc
v_rte: rte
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
 .global t_snd3,h_fm,h_fm2,h_song,s_kinit,s_tick
h_fm: movem.l %d0/%a0,-(%sp)
 moveq #0,%d0
 move.b %d1,%d0
 lea 0xFFFFFB00,%a0
 adda.w %d0,%a0
 cmpi.b #0x20,%d0
 bcs.s 2f
 cmp.b (%a0),%d2
 bne.s 2f
 cmpi.b #0xA5,%d2
 bne.s 1f
2: move.b %d2,(%a0)
 movea.w rqp,%a0
 cmpa.w #0xFA40,%a0
 bcc.s 1f
 move.b %d1,(%a0)+
 move.b %d2,(%a0)+
 move.w %a0,rqp
1: movem.l (%sp)+,%d0/%a0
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
s_kinit: movem.l %d2-%d7/%a2-%a6,-(%sp)
 jsr K_INIT
 movem.l (%sp)+,%d2-%d7/%a2-%a6
 rts
s_tick: movem.l %d2-%d7/%a2-%a6,-(%sp)
 lea KB2,%a2
 jsr K_TICK
 movem.l (%sp)+,%d2-%d7/%a2-%a6
 rts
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
 BV rqp,0xFFF6B0
 BV chm,0xFFF6B2
 BV sacc,0xFFF6B6
 BV swr,0xFFF6B8
 BV schg,0xFFF6B9
 BV nst,0xFFF6BA
 BV mbind,0xFF2F40
 BV pqd,0xFF2F80
