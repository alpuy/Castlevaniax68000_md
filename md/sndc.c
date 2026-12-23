/* sonido: ticks de KMDRV + traduccion YM2151 -> YM2612 (5 voces) + PSG (3) + DAC via Z80 */
typedef unsigned char u8; typedef unsigned short u16; typedef unsigned long u32; typedef signed char s8;
#define V8(a) (*(volatile u8*)(a))
#define V16(a) (*(volatile u16*)(a))
#define V32(a) (*(volatile u32*)(a))
extern u8 KT_LOCK,KT_R,KT_8; extern u32 KT_ADP; extern const u32 KINIT[]; extern const u16 T_FN[],T_PT[]; extern const u8 T_CHM[],T_Z80[],T_Z80E[];
extern void s_kinit(void),s_ticks(u16 n); extern u8*s_out; extern u8 s_push(const u8*st,u16 n,u8 w); extern u16 s_ops(const u8*q,u16 n,u8*st,const u8*chm);
extern u16 rqp; extern const u8*chm; extern u16 sacc; extern u8 swr,schg,nst;
#define RQ 0xFFF780UL
#define RQE 0xFFFA40UL
#define ST ((u8*)0xFFFA40UL)
typedef struct{ u8 con,kc,kf,d1r,d2r,d1l,tl[4],pad[2]; }CH; 
#define SH ((CH*)0xFFF6C0UL)
typedef struct{ u16 env; u8 on,ph,ch,rr; u16 pad; }PS; 
#define PSG ((PS*)0xFFF720UL)
#define Z(a) V8(0xA00000UL+(a))
static const u8 IDX[16]={0,1,2,3,3,4,5,6,6,7,8,9,9,10,11,11}, KCH[5]={0,1,2,4,5}, CAR[8]={8,8,8,8,12,14,14,15};
/* por cada 2 cuadros */
static const u16 DEC[32]={0,2,4,6,8,10,14,22,30,42,60,84,120,168,238,336,476,674,952,1346,1904,2694,3810,5388,7620,10776,15238,21550,30476,43100,60000,65000};
#define frm V8(0xFFF6BB)
static void busreq(void){ V16(0xA11100)=0x100; while(V16(0xA11100)&0x100); }
static void busrel(void){ V16(0xA11100)=0; }
static void fm(u8 pt,u8 r,u8 v){ volatile u8*q=ST+nst*3; q[0]=pt; q[1]=r; q[2]=v; nst++; }
static void flush(void){ if(!nst) return; busreq(); u8 w=s_push(ST,nst,swr); swr=w; Z(0x1300)=w; busrel(); nst=0; }
static void one(u8 r,u8 v){
  if(r==8){ u8 c=v&7,p=chm[c]; if(p<5) fm(0,0x28,((v&0x78)<<1)|KCH[p]); else { PS*s=&PSG[p-8]; s->ch=c; if(v&0x78){ if(!s->on){s->env=0;s->ph=0;} s->on=1; } else s->on=0; } return; }
  if(r<0x20) return;
  u8 c=r&7,p=chm[c],g=r>>3; CH*h=&SH[c]; u8 pt=0,n=p; if(n>=3){n-=3;pt=2;}
  if(g>=8){ u8 s=g&3,t=(g>>2)-2;
    if(p<5){ static const u8 M[6]={0x7f,0x7f,0xdf,0x1f,0x1f,0xff}; fm(pt,0x30+(t<<4)+(s<<2)+n,v&M[t]); }
    else if(t==1) h->tl[s]=v&0x7f; else if(s==3){ if(t==3)h->d1r=v&31; else if(t==4)h->d2r=v&31; else if(t==5){h->d1l=v>>4; PSG[p-8].rr=v&15;} }
    return; }
  switch(g){
   case 4: h->con=v; if(p<5){ fm(pt,0xB0+n,v&0x3f); fm(pt,0xB4+n,((v&0x40)<<1)|((v&0x80)>>1)); } break;
   case 5: h->kc=v; if(p<5){ u16 f=T_FN[((u16)IDX[v&15]<<6)+(h->kf>>2)]; fm(pt,0xA4+n,((v&0x70)>>1)|(f>>8)); fm(pt,0xA0+n,(u8)f); } break;
   case 6: h->kf=v; break; } }
static void psg(void){ for(u16 i=0;i<3;i++){ PS*s=&PSG[i]; CH*h=&SH[s->ch]; u16 a=15; 
  { u16 r; if(!s->on) r=DEC[(s->rr<<1)+1]; else if(!s->ph){ r=DEC[h->d1r]; if((s->env>>8)*2>=(h->d1l==15?93:h->d1l*3)) s->ph=1; } else r=DEC[h->d2r]; u16 e=s->env+r; if(e<s->env||e>0x4000)e=0x4000; s->env=e; }
  if((h->con&0xc0)&&s->env<0xf00){ u8 m=CAR[h->con&7],t=127; for(u16 k=0;k<4;k++) if(m>>k&1&&h->tl[k]<t)t=h->tl[k]; a=((u16)t*3>>3)+(s->env>>8)+3; if(a>15)a=15; }
  u16 n=T_PT[((u16)IDX[h->kc&15]<<6)+(h->kf>>2)]>>(h->kc>>4&7); while(n>1023)n>>=1;
  u8 b=0x80|(i<<5); V8(0xC00011)=b|(n&15); V8(0xC00011)=n>>4; V8(0xC00011)=b|0x10|a; } }
void s_init(void){ for(u32 a=0xFFEC00;a<0xFFFB00;a+=4) V32(a)=0; for(u32 a=0xFFFB00;a<0xFFFC00;a+=4)V32(a)=0xA5A5A5A5; rqp=(u16)RQ; chm=T_CHM;
  for(const u32*k=KINIT;*k;k+=2) V32(k[0])=k[1]; KT_8=1; s_kinit();
  V16(0xA11200)=0x100; busreq(); for(u16 i=0;i<0x2000;i++)Z(i)=0; for(u16 i=0;i<(u16)(T_Z80E-T_Z80);i++)Z(i)=T_Z80[i];
  V16(0xA11200)=0; for(volatile u16 i=0;i<40;i++); V16(0xA11200)=0x100; busrel();
  for(u16 i=0;i<4;i++)V8(0xC00011)=0x9f|(i<<5);
  fm(0,0x22,0);fm(0,0x27,0);fm(0,0x2B,0x80);fm(0,0x2A,0x80); for(u8 i=0;i<3;i++){fm(0,0xB4+i,0xC0);fm(2,0xB4+i,0xC0);fm(0,0x28,i);fm(0,0x28,i+4);} flush(); }
void s_frame(void){ if(KT_LOCK) return;
  sacc+=1043; s_ticks(sacc>>8); sacc&=255;
  busreq(); u8 sp=(u8)(Z(0x1301)-swr-1);
  if(KT_ADP){ const u32*e=(u32*)KT_ADP; KT_ADP=0; u8 spd=3; if(!KT_R){ if(e[3]) e+=2; else spd=24; } if(e[1]){ u32 a=e[0]; u16 b=a>>15; Z(0x1303)=b;Z(0x1304)=b>>8;Z(0x1306)=a;Z(0x1307)=0x80|((a>>8)&0x7f);Z(0x1308)=e[1];Z(0x1309)=e[1]>>8;Z(0x130a)=spd;Z(0x1302)=1; } }
  busrel();
  if(schg){ schg=0; for(u16 i=0;i<5;i++)fm(0,0x28,KCH[i]); for(u16 i=0;i<3;i++)PSG[i].on=0; sp-=5; }
  u8*q=(u8*)RQ,*e=(u8*)(0xFF0000UL|rqp); if(sp>60)sp=60; /* como mucho 30 registros por cuadro: el resto espera al siguiente */
  if(q<e){ u16 left=sp>>1; for(;;){ u16 n=((u16)(e-q))>>1; if(n>left)n=left; if(!n)break; if(n>28)n=28; u16 k=s_ops(q,n,ST,chm); nst=((u16)((u32)s_out-(u32)ST)*43)>>7; q+=k*2; left-=k; if(k<n){ one(q[0],q[1]); q+=2; left--; } flush(); } } flush();
  u8*d=(u8*)RQ; while(q<e)*d++=*q++; rqp=(u16)(u32)d; if((frm^=1)) psg(); }
