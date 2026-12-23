#include "eng.h"
typedef unsigned char u8; typedef unsigned short u16; typedef unsigned long u32; typedef short s16;
typedef struct {u32 d[8]; u32 a[7];} R;
#define V8(a) (*(volatile u8*)(a))
#define V16(a) (*(volatile u16*)(a))
#define V32(a) (*(volatile u32*)(a))
#define VDPD16 V16(0xC00000)
#define VDPD32 V32(0xC00000)
#define VDPC16 V16(0xC00004)
#define VDPC32 V32(0xC00004)
#define VAR(o) V16(RB+(o))
#define TVCHK ((u32*)A_TVCHK)
#define PCGSRC ((u32*)A_PCGSRC)
#define SLOTPAL ((u8*)A_SLOTPAL)
#define SLOTCACHE ((u8*)A_SLOTCACHE)
#define COWNER ((u8*)A_COWNER)
#define CAGE ((u16*)A_CAGE)
#define SAT ((u16*)A_SAT)
typedef struct {u32 key,ptr,size;} LZ; typedef struct {u32 a5,a4,n,out;} MP;
typedef struct {u16*tab;u8*tiles;s16*ref;u8*lut;u8*lin;u8*lutb;u8*linb;u32 r;} SEC;
extern const LZ T_LZE[]; extern const MP T_MAP[]; extern const SEC T_SEC[]; extern const u8 T_ZERO[],T_FONT[]; extern const u16 T_RGB[],T_FMAP[];
extern const u8 T_BOOTV[],T_TV48[],T_TV68[],T_PCG0[];
extern u16 curfile,nfree,frame,npq,satready,nsat,cursec,ovn,allocfail,lastsnd,padstate,sprdrop,boxmode; extern u32 tmpbind; extern u32 mbind[16]; extern u16*tabp; extern u8*tilep; extern u8 pqd[NPBUF]; extern u16 startsec;
extern u16 pm0,pm1; extern u8 bgt[2],scA,scB; extern u8 bgon;
#define CHK ((u16*)0xFF4800)
#define CHR ((u16*)0xFF4A00)   /* celdas que usan cada ranura */
#define CHN ((u8*)0xFF3C00)    /* siguiente en la cadena */
#define CHH ((u8*)0xFF4300)    /* cabeza de cadena */
#define PQS ((u32*)0xFF4060)   /* origen de cada bloque a subir */
extern u16 vcnt,pend,dispcnt,chbud,vcn,blankw; extern u16 chlive,chclk,spclk;
#define CHB (BGBASE+NSLOT-256)
/* por seccion: pagina0, pagina1, tabla ebc000, tabla ebe000 -> plano (0=A,1=B,2=nada); scroll A, scroll B (0,1=paginas 2=BG0 3=BG1) */
extern const u16 T_TXTT[],T_TXTM[]; extern const u32 T_TXTN; extern u8 txton;
static const u8 LAY[27][6]={{2,2,2,2,0,0},{0,1,2,2,0,1},{0,1,2,2,0,1},{0,2,1,2,0,3},{0,2,1,2,0,3},{0,2,2,1,0,2},{0,1,2,2,0,1},{0,1,2,2,0,1},{0,1,2,2,0,1},{0,1,2,2,0,1},{0,1,2,2,0,1},{0,1,2,2,0,1},
 {0,1,2,0,0,1},{0,1,2,2,0,1},{1,2,2,0,0,0},{0,1,2,2,0,1},{0,1,2,2,0,1},{1,2,2,0,2,0},{0,1,2,2,0,1},{0,1,2,2,0,1},{0,1,2,2,0,1},{0,1,2,2,0,1},{0,1,2,2,0,1},{0,1,2,2,0,1},{0,1,2,2,0,1},{0,1,2,2,0,1},{0,1,2,2,0,1}};
extern void blkcopy(void*d,const void*s,u32 n); extern void recolor(u8*d,const u8*s,const u8*lut);
static inline u16 irqoff(void){u16 s; __asm__ volatile("move.w %%sr,%0\n\tori.w #0x700,%%sr":"=d"(s)); return s;}
static inline void irqon(u16 s){__asm__ volatile("move.w %0,%%sr"::"d"(s):"cc");}
#define VW(a) (0x40000000UL|((u32)((a)&0x3fff)<<16)|((u32)(a)>>14))
static u32 xmap(u32 a){ u32 b=0,p=0; for(int i=0;i<16;i+=2) if(mbind[i]&&mbind[i]<=a&&mbind[i]>=b){b=mbind[i];p=mbind[i+1];} return b?p+(a-b):(u32)T_ZERO; }
static u32 xl(u32 a){ a&=0xffffff;
  if(a>=0x600000&&a<0x680000){u32 p=TVCHK[(a-0x600000)>>11]&0xffffff; return p?p+(a&0x7ff):(u32)T_ZERO;}
  if(a>=0x700000&&a<0x740000) return xmap(a);
  if(a>=TMPB&&a<TMPB+0x4000&&tmpbind) return tmpbind+(a-TMPB);
  return a; }
void c_lze(R*r){ u32 s=r->a[5]&0xffffff,d=r->a[6]&0xffffff,key;
  if(s>=0x700000) key=((u32)curfile<<24)|(s-0x702C72); else key=0xFF000000UL|(s-0x10000);
  const LZ*l=T_LZE; while(l->key!=key){ if(l->key==0xffffffffUL){ V32(RB+0x2df0)=key; r->a[6]=0; return;} l++; }
  r->a[6]=l->size;
  if(d==TMPB) tmpbind=l->ptr;
  else if(d>=0x700000&&d<0x740000){ int f=0; for(int i=0;i<16;i+=2) if(mbind[i]>d&&mbind[i]<d+l->size) mbind[i]=0; for(int i=0;i<16;i+=2) if(mbind[i]==d){f=1;mbind[i+1]=l->ptr;break;} if(!f) for(int i=0;i<16;i+=2) if(!mbind[i]){mbind[i]=d;mbind[i+1]=l->ptr;break;} }
  else if(d>=0x600000&&d<0x680000){ u32 p=l->ptr; u16 z=p==(u32)T_ZERO; for(u32 c=(d-0x600000)>>11,n=(l->size+0x7ff)>>11;n--&&c<256;c++) {TVCHK[c]=p; if(!z)p+=0x800;} }
  else if(d>=0xFF6000&&d<0xFF8000){ u32 n=l->size; if(n>0x2000)n=0x2000; blkcopy((void*)d,(void*)l->ptr,(n+3)&~3); }
}
/* partidas: 48 bytes del juego en SRAM (0x200001, bytes impares, conmutada con A130F1) + marca y suma */
#define SRB(i) (*(volatile u8*)(0x200001UL+((u32)(i)<<1)))
void c_sram(u8*p,u16 wr){ u16 z=irqoff(),s=0x1993; *(volatile u8*)0xA130F1=1;
  if(wr){ for(u16 i=0;i<48;i++){ u8 v=p[i]; SRB(i+4)=v; s=s*3+v; } SRB(0)='D'; SRB(1)='X'; SRB(2)=s>>8; SRB(3)=s; }
  else { for(u16 i=0;i<48;i++) s=s*3+SRB(i+4); u16 ok=SRB(0)=='D'&&SRB(1)=='X'&&SRB(2)==(u8)(s>>8)&&SRB(3)==(u8)s; for(u16 i=0;i<48;i++) p[i]=ok?SRB(i+4):0; }
  *(volatile u8*)0xA130F1=0; irqon(z); }
void c_save(R*r){ c_sram((u8*)r->a[2],1); r->d[2]=0; }
void c_file(R*r){ if((r->a[0]&0xffffff)==0x1377a){ c_sram((u8*)r->a[2],0); r->d[2]=0; return; } u16 k=0; u32 b=0x10000+0x3562,a=r->a[0]; while(a>=b+0x18){b+=0x18;k++;} curfile=k; r->d[2]=0; }
void c_map(R*r){ u32 a5=xl(r->a[5]),a4=xl(r->a[4]),d=r->a[6]&0xffffff; u16 n=(u16)r->d[7]<<6; const MP*m=T_MAP;
  while(m->out&&!(m->a5==a5&&m->a4==a4&&m->n==n)) m++;
  r->a[6]+=(u32)n<<5; r->a[4]+=(u32)n<<1; r->d[7]=0xffff;
  if(!m->out){V32(RB+0x2df4)=a4; return;} u32 p=m->out; for(u32 c=(d-0x600000)>>11,k=((u32)n<<5)>>11;k--&&c<256;c++,p+=0x800) TVCHK[c]=p; }
extern void chconv(const u8*l,const u8*f);
static void chup(u16 i){ u16 k=CHK[i],n=k&255; u16 z=irqoff(); VDPC32=VW((CHB+i)<<5); chconv(T_SEC[cursec].lutb+(k&0xf00),(u8*)PCGSRC[n>>2]+((n&3)<<5)); irqon(z); }
/* cache de caracteres (caracter,paleta) -> ranura 1..255, con cadenas y cuenta de uso; 0 = no cabe */
#define HK(k) ((((k)>>2)&63)|(((k)>>2)&0xC0))
static u16 chget(u16 k){ u8 h=HK(k); u16 i=CHH[h]; while(i){ if(CHK[i]==k) return i; i=CHN[i]; }
  if(chlive>=255){ allocfail++; return 0; }
  i=chclk; do{ if(++i>255) i=1; }while(CHR[i]); chclk=i;
  if(CHK[i]!=0xffff){ u8 g=HK(CHK[i]); u16 j=CHH[g]; if(j==i) CHH[g]=CHN[i]; else { while(CHN[j]!=i) j=CHN[j]; CHN[j]=CHN[i]; } }
  CHK[i]=k; CHN[i]=CHH[h]; CHH[h]=i; chup(i); return i; }
static void chdirty(u16 g){ for(u16 b=0;b<4;b++){ u16 i=CHH[g|b<<6]; while(i){ if((CHK[i]&255)>>2==g) { if(CHR[i]) { chup(i); if(chbud)chbud--; } else CHK[i]|=0x8000; } i=CHN[i]; } } }
static inline void chfree(u16 n){ if(n&&!--CHR[n]) chlive--; }
static void bgcell(u16 pl,u16 row,u16 col,u16 w){ u16 n=w&255,c=w>>8&15; u32*q=(u32*)(PCGSRC[n>>2]+((n&3)<<5)); u16 e=!(q[0]||q[1]||q[2]||q[3]||q[4]||q[5]||q[6]||q[7]);
  u16 ov=cursec==12||(cursec==14&&col>31); if(cursec==12||cursec==14) col&=31;
  if(e&&ov) return;
  u16*s=(u16*)A_SHN+pl*4096+((row&63)<<6)+(col&63); if(!e)n=chget(c<<8|n); if(!e&&!n) e=1; u16 v=e?0:0x2000|(w&0xC000)|((c&15)<<8)|n; u16 o=*s; if(o==v) return;
  u16 z=irqoff(); *s=v; if(!e&&!CHR[n]++) chlive++; if(o&0x2000) chfree(o&255); else { o&=0x7ff; u16*sm=(u16*)A_SLOTMAP,*rf=(u16*)A_REF; if(o){u16 sl=sm[o]; if(sl&&--rf[sl]==0){sm[o]=0;((u16*)A_FREE)[nfree++]=sl;}} }
  VDPC32=VW(0xC000+(pl<<13)+((row&63)<<7)+((col&63)<<1)); VDPD16=e?BGBASE:(CHB+n)|((u16)T_SEC[cursec].linb[c]<<13)|((w&0xC000)>>3); irqon(z); }
void c_bgm(R*r){ u32 a=r->a[6]&0xffffff; u16 pl=bgt[a>>13&1]; if(!bgon||pl>1||a<0x6BC000||a>=0x6C0000) return; u16 d=(u16)r->d[0]; const u16*m=(u16*)xl((r->a[4]&0xffffff)+((u32)(d&0x3fff)<<5)); u16 row=(a&0x1fff)>>7,col=(a&127)>>1,fx=d&0xC000;
  if(cursec==12||cursec==14){ for(u16 y=0;y<4;y++) for(u16 x=0;x<4;x++){ u16 w=m[((d&0x8000)?3-y:y)*4+((d&0x4000)?3-x:x)]; bgcell(pl,row+y,col+x,w^fx);} return; }
  /* via rapida: si el caracter ya esta en la cache y la celda no cambia de tipo, solo se escribe el nombre */
  const u8*lin=T_SEC[cursec].linb; s16 dx=(d&0x4000)?-1:1,dy=0; if(d&0x4000){m+=3;dy=8;} if(d&0x8000){m+=12;dy-=8;} 
  for(u16 y=0;y<4;y++,m+=dy){ u16 rw=(row+y)&63; u16*sh=(u16*)A_SHN+(pl?4096:0)+(rw<<6); u32 vb=VW(0xC000+(pl<<13)+(rw<<7));
    for(u16 x=0;x<4;x++,m+=dx){ u16 w=*m^fx,k=w&0xfff,c=(col+x)&63; u16*s=sh+c; u16 i=CHH[HK(k)]; while(i&&CHK[i]!=k) i=CHN[i];
      if(i&&((*s&0x2000)||!(*s&0x7ff))){ u16 v=0x2000|(w&0xC000)|(k&0xf00)|i,o=*s; if(o==v) continue; *s=v; if(!CHR[i]++)chlive++; if(o&0x2000)chfree(o&255); w=(CHB+i)|((u16)lin[k>>8]<<13)|((w&0xC000)>>3); u16 z=irqoff(); VDPC32=vb+((u32)(c<<1)<<16); VDPD16=w; irqon(z); }
      else bgcell(pl,rw,c,w); } } }
/* trap 8: move.w (a3)+,d0 ; trap 9: move.w (d8,a1,d2.w),d0 con a1/a3 virtuales */
void c_t8(R*r){ r->d[0]=(r->d[0]&0xffff0000UL)|*(u16*)xl(r->a[3]); r->a[3]+=2; }
void c_t9(R*r,u32 d8){ r->d[0]=(r->d[0]&0xffff0000UL)|*(u16*)xl(r->a[1]+(s16)r->d[2]+(d8&0xff)); }
/* copia generica: devuelve sin copiar si el destino es memoria de video virtual */
static void cp(u32 s,u32 d,u32 n){ d&=0xffffff;
  if(d>=0x6B8000&&d<0x6C0000){ u32 p=xl(s); u16 k=(d-0x6B8000)>>7; if(d&0x7f) return; if(bgon&&k>=128&&bgt[(k-128)>>6]<2){ u16 pl=bgt[(k-128)>>6]; const u16*m=(u16*)p; for(u32 o=d&0x1fff;n>=2&&o<0x2000;n-=2,o+=2) bgcell(pl,o>>7,(o&127)>>1,*m++); return; } n=(n+127)>>7; u16 m=n>256-k?256-k:n; u32*q=PCGSRC+k; while(m--){ if(*q++==p){p+=128;k++;continue;} PCGSRC[k]=p;SLOTPAL[k]=0xff; if(bgon&&k<64){ chdirty(k); if(vcn){ if(!chbud){k++;break;} } } k++; p+=128;} return; }
  if(d<0xFF0000) return;
  if(d==TMPB) tmpbind=0;
  s=xl(s); u8*q=(u8*)d,*w=(u8*)s; if(!((s|d)&1)){ while(n>=4){*(u32*)q=*(u32*)w;q+=4;w+=4;n-=4;} } while(n--)*q++=*w++; }
void c_3954(R*r){ u32 n=(u16)r->d[2]; cp(r->a[3],r->a[4],n); r->a[0]=r->a[3]+n; r->a[1]=r->a[4]+n; r->d[2]=0; }
void c_cp256(R*r){ cp(r->a[0],r->a[1],256); r->a[0]+=256; r->a[1]+=256; }
void c_cp128(R*r){ cp(r->a[0],r->a[1],128); r->a[0]+=128; r->a[1]+=128; }
void c_cp64(R*r){ cp(r->a[0],r->a[1],64); r->a[0]+=64; r->a[1]+=64; }
void c_fill(R*r){ u32 d=r->a[1]&0xffffff,v=r->d[0]; r->a[1]+=256; if(d>=0x6B8000&&d<0x6C0000){u16 k=(d-0x6B8000)>>7; PCGSRC[k]=0;PCGSRC[k+1]=0;SLOTPAL[k]=SLOTPAL[k+1]=0xff;return;} if(d<0xFF0000)return; u32*q=(u32*)d; for(int i=0;i<64;i++)*q++=v; }
static void clm(u16 c){ for(u16 i=0;i<32;i++) TVCHK[c+i]=(u32)T_ZERO; ovn=0; for(u16 i=0;i<256;i++)((u32*)A_OVL)[i]=0; }
void c_clm5(R*r){clm(0xA0);} void c_clm7(R*r){clm(0xE0);}
static void vset(u32 d,u32 n,u32 v){ d&=0xffffff; if(d>=0x600000&&d<0x680000){ for(u32 c=(d-0x600000+0x7ff)>>11,e=(d-0x600000+n*4)>>11;c<e&&c<256;c++)TVCHK[c]=(u32)T_ZERO; ovn=0; for(u16 i=0;i<256;i++)((u32*)A_OVL)[i]=0; return; }
  if(d<0xFF0000) return; if(d>=0xFF5000&&d<0xFF6000){ tmpbind=0; if(d+n*4>0xFF6000) n=(0xFF6000-d)>>2; } u32*q=(u32*)d; while(n--)*q++=v; }
#define CNT(k) ((u32)(u16)r->d[k]+1)
void c_vsA(R*r){ u32 n=CNT(0); vset(r->a[0],n,r->d[1]); r->a[0]+=n*4; r->d[0]|=0xffff; }
void c_vsB(R*r){ u32 n=CNT(1); vset(r->a[1],n,r->d[0]); r->a[1]+=n*4; r->d[1]|=0xffff; }
void c_vsC(R*r){ u32 n=CNT(0); vset(r->a[6],n,r->d[1]); r->a[6]+=n*4; r->d[0]|=0xffff; }
void c_vsD(R*r){ u32 n=CNT(1); vset(r->a[0],n,r->d[0]); r->a[0]+=n*4; r->d[1]|=0xffff; }
/* se llama en cada tick con el cuadro de animacion actual: lo que no quepa hoy se pone al dia en el siguiente */
void c_vcA(R*r){ u32 n=CNT(1); vcn=1; cp(r->a[1],r->a[2],n*4); vcn=0; r->a[1]+=n*4; r->a[2]+=n*4; r->d[1]|=0xffff; }
void c_vcB(R*r){ u32 n=CNT(0); cp(r->a[1],r->a[2],n*4); r->a[1]+=n*4; r->a[2]+=n*4; r->d[0]|=0xffff; }
/* limpieza de paginas graficas */
static void clrpage(u16 mask){ u16*s=(u16*)A_SHN,*sm=(u16*)A_SLOTMAP,*rf=(u16*)A_REF,*fr=(u16*)A_FREE;
  for(u16 p=0;p<2;p++) if(mask>>p&1){ u16*q=s+p*4096; for(u16 row=0;row<64;row++){ u16 z=irqoff(); 
     for(u16 i=0;i<64;i++,q++){ u16 o=*q; if(o){ *q=0; if(o&0x2000){chfree(o&255);o=0;} o&=0x7ff; if(o){u16 sl=sm[o]; if(sl&&--rf[sl]==0){sm[o]=0;fr[nfree++]=sl;}}}}
     VDPC32=VW(0xC000+(p<<13)+(row<<7)); u32 b=((u32)BGBASE<<16)|BGBASE; for(u16 i=0;i<32;i++)VDPD32=b; irqon(z);} } }
static u16 pmask(u16 v){return v==0xffff?0:v?2:1;}
void c_clr2(R*r){clrpage(pmask(pm0)|pmask(pm1));} void c_clr0(R*r){clrpage(pmask(pm0));} void c_clr1(R*r){clrpage(pmask(pm1));}
static void winclr(u16 row0){ for(u16 y=row0;y<32;y++){u16 z=irqoff(); VDPC32=VW(0xB000+(y<<6)); u32 b=0x80008000UL|((u32)FONTB<<16)|FONTB; for(u16 i=0;i<16;i++)VDPD32=b; irqon(z);} }
void c_txtclr0(R*r){winclr(0);} void c_txtclr4(R*r){winclr(4);}
void c_char(R*r){ u16 o=(u16)r->d[0]; u16 y=o>>10,x=o&127,c=((u16)r->d[1])&0xff; r->d[0]=(r->d[0]&0xffff0000UL)|(u16)(o+1); r->d[1]=(r->d[1]&0xffff0000UL)|(u16)(c<<5);
  if(x<32&&y<32){u16 z=irqoff(); VDPC32=VW(0xB000+(y<<6)+(x<<1)); VDPD16=0x8000|(FONTB+(c<96?c:0)); irqon(z);} }
/* ---- sprites ---- */
u16 c_miss(u16 k,u16 pc){ if(!PCGSRC[k]) return 0xffff; u8 ci=SLOTCACHE[k]; if(npq>=NPBUF){sprdrop++;return 0xffff;}
  if(ci==0xff){ u16 i=spclk,n=NCACHE; while(n--){ if(++i>=NCACHE)i=0; if((u16)(frame-CAGE[i])>6)goto ok; }
    n=NCACHE; while(n--){ if(++i>=NCACHE)i=0; if(frame!=CAGE[i])goto ok; } sprdrop++; return 0xffff;
    ok: spclk=i; ci=i; SLOTCACHE[COWNER[ci]]=0xff; COWNER[ci]=k; SLOTCACHE[k]=ci; }
  { u32 p=PCGSRC[k]; if(pc==1&&(p&0x1ffff)<=0x1ff80) PQS[npq]=p; else { u32 b=A_PBUF+((u32)npq<<7); PQS[npq]=b; recolor((u8*)b,(u8*)p,T_SEC[cursec].lut+((u16)pc<<8)); } } pqd[npq++]=ci; SLOTPAL[k]=pc; return ci; }
extern const u16 T_ATR[]; extern u16 build(const u16*s,const u16*e,const u16*atr); extern void palhalf(const s16*ref,const u16*rgb,u16 n);
void c_build(void){ satready=0; /* npq lo vacia c_flush: puede haber subidas pendientes del tick anterior */ frame++; u16 n=VAR(0xca4)==7?0:build((u16*)(RB+0x1c72),(u16*)V32(RB+0xcb2),T_ATR+((u16)cursec<<8)); /* 7: escena de entrada, sin fondo */ chbud=10;
  if(n) SAT[n*4-3]&=0xff00; else {SAT[0]=0;SAT[1]=0x500;SAT[2]=0;SAT[3]=0;n=1;}
  nsat=n; satready=1; }
static void dma(u32 s,u16 d,u16 n){ s>>=1; n>>=1; VDPC16=0x8f02; VDPC16=0x9300|(n&255);VDPC16=0x9400|(n>>8);VDPC16=0x9500|(s&255);VDPC16=0x9600|(s>>8&255);VDPC16=0x9700|(s>>16&127); V32(RB+0x2de0)=VW(d)|0x80; VDPC16=V16(RB+0x2de0); VDPC16=V16(RB+0x2de2); }
void c_flush(void){ const SEC*S=&T_SEC[cursec];
  V16(0xA11100)=0x100; while(V16(0xA11100)&0x100); 
  u16 done=satready; if(satready){ dispcnt++; dma(A_SAT,0xB800,nsat<<3); for(u16 i=0;i<npq;i++) dma(PQS[i],(u16)pqd[i]<<7,128); npq=0; satready=0; }
  V16(0xA11100)=0;
  u16 r1=V16(SH_VC+0x10); 
  if(!done&&VAR(0xcae)) goto pal2; { u16 a=scA,b=scB,sw=0; if(!bgon&&(r1&3)>=2){sw=1;a=1;b=0;}
    VDPC16=0x8200|(sw?0x38:0x30); VDPC16=0x8400|(sw?6:7); u16 crop=boxmode?0:24; static const u8 of[4]={0x18,0x20,0x40,0x44};
    const u16*pa=(u16*)(SH_CRTC+of[a]),*pb=(u16*)(SH_CRTC+of[b]);
    if(txton){ u16 ax=-pa[0],x=VAR(0xaa4),b0=-(VAR(0xcac)&0x1ff),b1=-(x>>2),b2=-(x>>1); for(u16 i=0;i<28;i++){ VDPC32=VW(0xBC00+(i<<5)); VDPD16=ax; VDPD16=i<4?b0:i<12?b1:b2; } VDPC32=0x40000010UL; VDPD16=pa[1]+crop; VDPD16=crop; goto pal; }
    VDPC32=VW(0xBC00); VDPD16=-pa[0]; VDPD16=-pb[0]; VDPC32=0x40000010UL; VDPD16=pa[1]+crop; VDPD16=pb[1]+crop; }
  pal: VDPC16=0x9200|(boxmode?28:4);
  pal2:;
  static const u32 PA[2]={0xC0000000UL,0xC0400000UL}; u16 h=vcnt&1; VDPC32=PA[h]; palhalf(S->ref+(h?32:0),T_RGB,31); }
extern void cellw(u16 w,u32 a5);
void c_sec(u16 sec,u16 keep){ const SEC*S=&T_SEC[sec]; clrpage(3); cursec=sec; { const u8*l=LAY[sec]; pm0=l[0]>1?0xffff:(u16)l[0]<<13; pm1=l[1]>1?0xffff:(u16)l[1]<<13; bgt[0]=l[2];bgt[1]=l[3];scA=l[4];scB=l[5]; bgon=l[2]<2||l[3]<2; for(u16 i=0;i<256;i++){CHK[i]=0xffff;CHR[i]=0;CHN[i]=0;CHH[i]=0;} chlive=0;chclk=0; } tabp=S->tab; tilep=S->tiles; u16*fr=(u16*)A_FREE; 
  for(u16 i=0;i<2048;i++)((u16*)A_SLOTMAP)[i]=0; for(u16 i=0;i<1024;i++)((u16*)A_REF)[i]=0; nfree=0; for(u16 i=(bgon||sec==0?NSLOT-256:NSLOT)-1;i>0;i--)fr[nfree++]=i;
  for(u16 i=0;i<256;i++){SLOTPAL[i]=0xff;} if(!keep)for(u16 i=0xA0;i<256;i++)if(i<0xD0||i>=0xE0)TVCHK[i]=(u32)T_ZERO; { const u8*f=T_FONT,*l=S->lut; for(u16 t=0;t<192;t++){u16 z=irqoff(); VDPC32=VW(FONTB*32+(t<<4)); for(u16 i=0;i<8;i++,f+=2)VDPD16=(l[f[0]]<<8)|l[f[1]]; irqon(z);} } { u16 i=0; while(i<2048&&(S->tab[i]&0x7ff))i++; blankw=i<2048?i:0xffff; } ovn=0; for(u16 i=0;i<256;i++)((u32*)A_OVL)[i]=0; txton=0; VDPC16=0x8B00; }
/* vuelve a pintar las paginas visibles (mapas horizontales de tiras de 32x256) */
static void redraw(void){ for(u16 p=0;p<2;p++){ u32 b=p?0x670000:0x650000; u16 x=VAR(0x1930+p*4)>>5; for(u16 i=0;i<13;i++,x++){ const u16*m=(u16*)xl(b+((u32)x<<8)); for(u16 r=0;r<32;r++){ const u16*q=m+(r>>2)*16+(r&3)*4; for(u16 c=0;c<4;c++) cellw(q[c],0x400001+((u32)p<<19)+((u32)r<<13)+((u32)(((x&15)<<2)+c)<<4)); } } } }
static void txtdraw(void){ const u16*f=T_TXTT; u16 z=irqoff(); VDPC32=VW(CHB<<5); for(u16 i=T_TXTN;i;i--)VDPD16=*f++; irqon(z); f=T_TXTM; for(u16 y=0;y<64;y++){ if(y==32)f=T_TXTM; z=irqoff(); VDPC32=VW(0xE000+(y<<7)); for(u16 x=0;x<64;x++)VDPD16=CHB+*f++; irqon(z);} VDPC16=0x8B02; txton=1; }
extern const u16 T_TIP[],T_TIM[],T_ENM[],T_ENP[],T_ENG[]; extern const u32 T_TIT[],T_TITE[],T_ENT[],T_ENTE[],T_ENN; extern const u8 T_ENL[]; extern void s_frame(void); extern void s_play(u16 n); extern void readpad_c(void);
static void vb(void){ while(VDPC16&8); while(!(VDPC16&8)); s_frame(); readpad_c(); }
/* imagen fija: tiles en 0, mapa en el plano B (E000), con fundidos */
static void pfade(const u16*p,u16 in){ for(u16 f=0;f<36;f++){ vb(); u16 l=f>>2; if(!in)l=8-l; VDPC32=0xC0000000UL; for(u16 i=0;i<64;i++){ u16 c=p[i],r=0; for(u16 k=1;k<16;k+=4){ u16 v=c>>k&7; v=(u16)(v*l)>>3; r|=v<<k; } VDPD16=r; } } }
static void vclr(void){ VDPC32=0x40000000UL; for(u32 i=0;i<16384;i++)VDPD32=0; }
static void pic(const u32*t,const u32*e,const u16*m,const u16*p){ VDPC16=0x8134; VDPC16=0x8F02; vclr(); VDPC32=0x40000010UL; VDPD32=0;
  VDPC32=0xC0000000UL; for(u16 i=0;i<64;i++)VDPD16=0; VDPC32=0x40000000UL; while(t<e) VDPD32=*t++;
  for(u16 y=0;y<28;y++){ VDPC32=0x60000003UL+((u32)y<<23); for(u16 x=0;x<32;x++) VDPD16=*m++; }
  VDPC16=0x9200; VDPC16=0x8230; VDPC16=0x8407; VDPC16=0x8B00; VDPC16=0x8174; pfade(p,1); }
void c_sec(u16 sec,u16 keep);
static void ending(void){ u16 z=irqoff(); s_play(0xFD); s_play(0xBF); pic(T_ENT,T_ENTE,T_ENM,T_ENP); const u16*g=T_ENG; u16 n=T_ENN,t=0; 
  while(n){ vb(); t++; if(t<*g) continue; g++; n--; VDPC32=VW(0x5000); u16 c=0; /* letras: 1bpp -> color 15 de la paleta 0 */
    for(u16 i=0;i<416;i++) if(g[i]&&c<440){ const u8*q=T_ENL+((u32)g[i]<<3); for(u16 y=0;y<8;y++){ u8 b=q[y]; u32 v=0; for(u16 x=0;x<8;x++,b<<=1) v=v<<4|(b&0x80?15:0); VDPD32=v; } c++; }
    c=0; for(u16 y=0;y<13;y++){ VDPC32=0x40000003UL+((u32)y<<23); for(u16 x=0;x<32;x++) VDPD16=*g++&&c<440?0x280+c++:0; } }
  for(;t<4880;t++) vb(); s_play(0xFF); pfade(T_ENP,0); for(t=0;t<60;t++)vb(); VDPC16=0x8134; vclr(); VDPC16=0x8174; VDPC16=0x9204; VDPC16=0x8F02; c_sec(0,1); VAR(0xcd4)=0; VAR(0xcd6)=0; VAR(0xca6)=3; irqon(z); }
void c_tick(void){ u16 st=VAR(0xca4); if(st<=2){ __asm__ volatile("jmp _start"); } if(st==13&&VAR(0xca6)<3) ending(); boxmode=!(st==8||st==9||st==7||st==10||st==11); if(st==11&&VAR(0xca6)==2&&cursec!=26){ c_sec(26,1); TVCHK[0xA0]=(u32)T_ZERO; } u16 sec=VAR(0xd06); while(sec>=24)sec-=24; if(st==7&&sec==0) sec=24; if(sec!=cursec&&(st==6||st==7||st==8)) c_sec(sec,1);
  if(cursec==0&&st==9&&VAR(0xada)==2){ c_sec(25,1); redraw(); }
  if(cursec==0&&st==9){ if(!txton) txtdraw(); if(pm0&&VAR(0x1930)>=0x100){ pm0=0; redraw(); } } }
static const u16 vregs[]={0x8004,0x8174,0x8230,0x832C,0x8407,0x855C,0x8600,0x8700,0x8800,0x8900,0x8AFF,0x8B00,0x8C00,0x8D2F,0x8E00,0x8F02,0x9011,0x9100,0x9204};
#define TSTF (*(volatile u16*)0xFF2DEE)
static u16 title(void){ if(TSTF==0x5A5A) return 6;
  s_play(0xB9); pic(T_TIT,T_TITE,T_TIM,T_TIP);
  while(!(*(volatile u8*)0xFF2DA2)&&TSTF!=0x5A5A) vb();
  s_play(0xFD); s_play(0x15); if(TSTF!=0x5A5A) for(u16 f=0;f<40;f++) vb(); 
  VDPC32=0xC0000000UL; for(u16 i=0;i<64;i++)VDPD16=0; VDPC32=0x40000000UL; for(u32 i=0;i<16384;i++)VDPD32=0; VDPC16=0x9204; return TSTF==0x5A5A?6:4; }
void c_init(void){ for(u16 i=0;i<19;i++)VDPC16=vregs[i]; VDPC16=0x8134;
  VDPC32=0x40000000UL; for(u32 i=0;i<16384;i++)VDPD32=0;
  VDPC32=0x40000010UL; for(u16 i=0;i<40;i++)VDPD16=0;
  blkcopy((void*)RB,T_BOOTV,0x2c74);
  for(u16 i=0;i<256;i++){SLOTCACHE[i]=0xff;SLOTPAL[i]=0xff;PCGSRC[i]=(u32)T_PCG0+((u32)i<<7);} for(u16 i=0;i<16;i++){TVCHK[0x90+i]=(u32)T_TV48+((u32)i<<11);TVCHK[0xD0+i]=(u32)T_TV68+((u32)i<<11);}  for(u16 i=0;i<NCACHE;i++){COWNER[i]=i;CAGE[i]=0;} frame=300;
  {extern void s_init(void); s_init();} { u16 t=title(); VDPC16=0x8134; VAR(0xca4)=t; } VAR(0xcae)=0;VAR(0xca6)=0;VAR(0xd06)=startsec; cursec=0xffff; winclr(0); c_sec(startsec,0); VDPC16=0x8174; }
