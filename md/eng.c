#include "eng.h"
typedef unsigned char u8; typedef unsigned short u16; typedef unsigned long u32; typedef short s16; typedef long s32;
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
typedef struct {u32 key,ptr,size;} LZ; typedef struct {u32 a5,a4,n; const u32*out;} MP;   /* out: un puntero por trozo de 2 KB (los repetidos se comparten) */
typedef struct {u16*tab;u8*tiles;s16*ref;const u8*const*lut;u8*lin;const u8*const*lutb;u8*linb;u32 r;} SEC;
extern const LZ T_LZE[]; extern const MP T_MAP[]; extern const SEC T_SEC[]; extern const u8 T_ZERO[],T_FONT[]; extern const u16 T_RGB[],T_FMAP[];
extern const u8 T_TABS[];   /* tabla de colores de cada fase */
#define RGBT (T_RGB+((u32)T_TABS[cursec]<<14))
extern const u8 T_BOOTV[],T_TV48[],T_TV68[],T_PCG0[];
extern u16 curfile,nfree,frame,npq,satready,nsat,cursec,ovn,allocfail,lastsnd,padstate,sprdrop,boxmode; extern u32 tmpbind,tmp2,tmp3; extern u32 mbind[16]; extern u16*tabp; extern u8*tilep; extern u8 pqd[NPBUF]; extern u16 startsec;
extern u16 pm0,pm1; extern u8 bgt[2],scA,scB; extern u8 bgon;
#define CHK ((u16*)0xFF4800)
#define CHR ((u16*)0xFF4A00)   /* celdas que usan cada ranura */
#define CHN ((u8*)0xFF3C00)    /* siguiente en la cadena */
#define CHH ((u8*)0xFF4300)    /* cabeza de cadena */
#define PQS ((u32*)0xFF4060)   /* origen de cada bloque a subir */
extern u16 vcnt,pend,dispcnt,chbud,vcn,blankw; extern u16 chlive,chclk,spclk;
#define CHB (BGBASE+NSLOT-256)
#define CHMAX (cursec==13?190:255)   /* fase 14: los ultimos 65 tiles son del engranaje pequeno */
extern const u16 T_B29[],T_B29T[],T_LLT[],T_LLM[]; extern const u32 T_B29N,T_LLN; extern const u8 T_CT3[],T_CT4[],T_LUT[]; extern const u16 T_CM3[],T_CM4[],T_LUS[]; extern u16 cull,cprio,fold,foldbw;
#define LUNAT 1328   /* tiles de la luna (fase 16): los 80 ultimos huecos de fondo */
/* por seccion: pagina0, pagina1, tabla ebc000, tabla ebe000 -> plano (0=A,1=B,2=nada); scroll A, scroll B (0,1=paginas 2=BG0 3=BG1) */
extern const u16 T_TXTT[],T_TXTM[]; extern const u32 T_TXTN; extern u8 txton;
static const u8 LAY[31][6]={{0,2,2,2,0,0},{0,1,2,2,0,1},{0,1,2,0,0,1},{0,2,2,2,0,3},{0,2,2,2,0,3},{0,2,2,1,0,2},{0,1,2,2,0,1},{0,1,2,2,0,1},{0,1,2,2,0,1},{0,1,2,2,0,1},{0,1,2,2,0,1},{0,1,2,2,0,1},{0,1,2,0,0,1},{1,1,2,0,2,1},{1,2,2,0,0,0},{0,1,2,2,0,1},{0,1,2,2,0,1},{1,2,2,0,2,0},{0,1,2,2,0,1},{0,1,2,2,0,1},{0,1,2,2,0,1},{0,1,2,2,0,1},{0,1,2,2,0,1},{0,1,2,2,0,1},{0,1,2,2,0,1},{0,1,2,0,0,1},{0,1,2,2,0,1},{0,1,2,2,0,1},{0,1,2,2,0,1},{2,2,2,1,0,2},{0,1,2,2,0,1}};
extern const u8*const T_LOR[]; extern void blkcopy(void*d,const void*s,u32 n); extern void recolor(u8*d,const u8*s,const u8*lut);
static inline u16 irqoff(void){u16 s; __asm__ volatile("move.w %%sr,%0\n\tori.w #0x700,%%sr":"=d"(s)); return s;}
static inline void irqon(u16 s){__asm__ volatile("move.w %0,%%sr"::"d"(s):"cc");}
#define VW(a) (0x40000000UL|((u32)((a)&0x3fff)<<16)|((u32)(a)>>14))
static u32 xmap(u32 a){ u32 b=0,p=0; for(int i=0;i<16;i+=2) if(mbind[i]&&mbind[i]<=a&&mbind[i]>=b){b=mbind[i];p=mbind[i+1];} return b?p+(a-b):(u32)T_ZERO; }
static u32 xl(u32 a){ a&=0xffffff;
  if(a>=0x600000&&a<0x680000){u32 p=TVCHK[(a-0x600000)>>11]&0xffffff; return p?p+(a&0x7ff):(u32)T_ZERO;}
  if(a>=0x700000&&a<0x740000) return xmap(a);
  if(a>=TMPB+0x1000&&a<TMPB+0x2800&&tmp2) return tmp2+(a-TMPB-0x1000);   /* segundo bufer (0x19592): se solapa con la cola del primero, vale el ultimo cargado */
  if(a>=TMPB+0x4000&&a<TMPB+0x6000&&tmp3) return tmp3+(a-TMPB-0x4000);
  if(a>=TMPB&&a<TMPB+0x6000&&tmpbind) return tmpbind+(a-TMPB);
  return a; }
u32 c_x(u32 a){ return xl(a); }
void c_lze(R*r){ u32 s=r->a[5]&0xffffff,d=r->a[6]&0xffffff,key;
  if(s>=0xFF5000&&s<0xFF6200) s=s-0xFF5000+0x715000;   /* la cola del fichero de graficos cae sobre la RAM reutilizada */
  if(s>=0x678000&&s<0x680000) key=0x20000000UL|(s-0x678000); else if(s>=0x700000) key=((u32)curfile<<24)|(s-0x702C72); else key=0xFF000000UL|(s-0x10000);
  const LZ*l=T_LZE; while(l->key!=key){ if(l->key==0xffffffffUL){ V32(RB+0x2df0)=key; r->a[6]=0; return;} l++; }
  r->a[6]=l->size;
  if(d==TMPB){ tmpbind=l->ptr; if(l->size>0x1000) tmp2=0; if(l->size>0x4000) tmp3=0; }
  else if(d>=0x700000&&d<0x740000){ int f=0; for(int i=0;i<16;i+=2) if(mbind[i]>d&&mbind[i]<d+l->size) mbind[i]=0; for(int i=0;i<16;i+=2) if(mbind[i]==d){f=1; u32 v=mbind[i+1]; mbind[i+1]=l->ptr; u16 li=0; int h=0; for(int k=0;k<16;k+=2) if(!mbind[k]){li++;h=k;} else if(mbind[k]==d+l->size) li=0x8000; if(li>=3&&li<0x8000&&v!=l->ptr){ mbind[h]=d+l->size; mbind[h+1]=v+l->size; } /* lo que no tapa el nuevo sigue siendo del anterior: el juego lo aprovecha (muros rotos, fase 15) */ break;} if(!f) for(int i=0;i<16;i+=2) if(!mbind[i]){mbind[i]=d;mbind[i+1]=l->ptr;break;} }
  else if(d>=0x600000&&d<0x680000){ u32 p=l->ptr; u16 z=p==(u32)T_ZERO; for(u32 c=(d-0x600000)>>11,n=(l->size+0x7ff)>>11;n--&&c<256;c++) {TVCHK[c]=p; if(!z)p+=0x800;} }
  else if(d>=0xFF6000&&d<0xFF8000){ if(d==TMPB+0x1000) tmp2=tmp3=l->ptr; u32 n=l->size; if(n>0x2000)n=0x2000; blkcopy((void*)d,(void*)l->ptr,(n+3)&~3); }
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
  if(!m->out){V32(RB+0x2df4)=a4; return;} const u32*p=m->out; for(u32 c=(d-0x600000)>>11,k=((d&0x7ff)+((u32)n<<5)+0x7ff)>>11;k--&&c<256;c++) TVCHK[c]=*p++; }
extern void chconv(const u8*l,const u8*f);
static void chup(u16 i){ u16 k=CHK[i],n=k&255; u16 z=irqoff(); VDPC32=VW((CHB+i)<<5); chconv(T_SEC[cursec].lutb[k>>8&15],(u8*)PCGSRC[n>>2]+((n&3)<<5)); irqon(z); }
/* cache de caracteres (caracter,paleta) -> ranura 1..255, con cadenas y cuenta de uso; 0 = no cabe */
#define HK(k) ((u8)((k)>>2))
static u16 chget(u16 k){ u8 h=HK(k); u16 i=CHH[h]; while(i){ if(CHK[i]==k) return i; i=CHN[i]; }
  if(chlive>=CHMAX){ allocfail++; return 0; }
  i=chclk; do{ if(++i>CHMAX) i=1; }while(CHR[i]); chclk=i;
  if(CHK[i]!=0xffff){ u8 g=HK(CHK[i]); u16 j=CHH[g]; if(j==i) CHH[g]=CHN[i]; else { while(CHN[j]!=i) j=CHN[j]; CHN[j]=CHN[i]; } }
  CHK[i]=k; CHN[i]=CHH[h]; CHH[h]=i; chup(i); return i; }
static void chdirty(u16 g){ for(u16 b=0;b<4;b++){ u16 i=CHH[g|b<<6]; while(i){ if((CHK[i]&255)>>2==g) { if(CHR[i]) { chup(i); if(chbud)chbud--; } else CHK[i]|=0x8000; } i=CHN[i]; } } }
static inline void chfree(u16 n){ if(n&&!--CHR[n]) chlive--; }

static void bgcell(u16 pl,u16 row,u16 col,u16 w){ if(cursec==29){ u16 v=T_B29[w&0xfff],z=irqoff(); row-=4; VDPC32=VW(0xC000+(pl<<13)+((row&63)<<7)+((col&63)<<1)); VDPD16=v?v^((w&0xC000)>>3):BGBASE; irqon(z); return; } u16 n=w&255,c=w>>8&15; u32*q=(u32*)(PCGSRC[n>>2]+((n&3)<<5)); u16 e=!(q[0]||q[1]||q[2]||q[3]||q[4]||q[5]||q[6]||q[7]);
  u16 ov=cursec==12||(cursec==14&&col>31)||(cursec==13&&row>31); if(cursec==12||cursec==14) col&=31; else if(cursec==13) row&=31;
  if(e&&ov) return;
  u16*s=(u16*)A_SHN+pl*4096+((row&63)<<6)+(col&63); if(!e)n=chget(c<<8|n); if(!e&&!n) e=1; u16 v=e?0:0x2000|(w&0xC000)|((c&15)<<8)|n; u16 o=*s; if(o==v) return;
  u16 z=irqoff(); *s=v; if(!e&&!CHR[n]++) chlive++; if(o&0x2000) chfree(o&255); else { o&=0x7ff; u16*sm=(u16*)A_SLOTMAP,*rf=(u16*)A_REF; if(o){u16 sl=sm[o]; if(sl&&--rf[sl]==0){sm[o]=0;((u16*)A_FREE)[nfree++]=sl;}} }
  VDPC32=VW(0xC000+(pl<<13)+((row&63)<<7)+((col&63)<<1)); VDPD16=e?BGBASE:(CHB+n)|((u16)T_SEC[cursec].linb[c]<<13)|((w&0xC000)>>3); irqon(z); }
/* fases 1 (interior) y 3: las dos mitades del mapa BG (cortinas y cristales) se funden con las escaleras en el plano delantero.
   Los originales se guardan en las filas 32-63 de las copias, que ahi no se usan */
/* Las celdas vacias se guardan como 0; lo que se ve es siempre: escalera, si no cortina, si no cristal */
static u16 vacio(u16 w){ const u32*q=(u32*)(PCGSRC[(w&255)>>2]+((w&3)<<5)); return !(q[3]||q[4]||q[0]||q[7]||q[1]||q[2]||q[5]||q[6]); }
void c_fold(u32 off){ u16*s=(u16*)(A_SHN+(off&0x1FFF)); bgcell(0,off>>7&31,off>>1&63,s[2048]?s[2048]:s[4096+2048]); }
static void __attribute__((optimize("O2"))) foldblk(u16 row,u16 col,const u16*m,s16 dx,s16 dj,u16 fx,u16 nx,u16 ny){ register u16 bw=foldbw; const u8*lin=T_SEC[cursec].linb; s16 pd=(row&32)?(4096+2048)*2:2048*2; u16 r=row&31,c=col&63; u16*s=(u16*)A_SHN+(r<<6)+c; u32 vb=VW(0xC000+(r<<7)+(c<<1)); s16 sal=128-(nx<<1); u8 h=0; dx<<=1; dj<<=1; nx--; ny--;
#define PP (*(u16*)((u8*)s+pd))
  do{ u32 v0=vb; s16 n=nx; u16 z=irqoff();
    do{ u16 w=*m^fx; m=(const u16*)((const u8*)m+dx); if(PP==w) goto sig; { u16 k=w&0xfff,q=0;
      if(k==bw) w=0; else { h=CHH[HK(k)]; q=h; while(q&&CHK[q]!=k) q=CHN[q]; if(!q&&vacio(w)){ foldbw=bw=k; w=0; } }   /* si esta en la cache no es vacio */
      if(!w&&!PP) goto sig; PP=w;
      if(pd!=4096){ if(s[2048]) goto sig; } else if(!w){ w=s[4096+2048]; k=w&0xfff; q=w?CHH[HK(k)]:0; while(q&&CHK[q]!=k) q=CHN[q]; }
      u16 o=*s; if(o&&!(o&0x2000)) goto sig; if(!q){ if(!w){ if(o){ *s=0; chfree(o&255); VDPC32=vb; VDPD16=BGBASE; } } else bgcell(0,(s-(u16*)A_SHN)>>6,(s-(u16*)A_SHN)&63,w); goto sig; }
      u16 v=0x2000|(w&0xC000)|(k&0xf00)|q; if(o==v) goto sig; *s=v; if(!CHR[q]++)chlive++; if(o)chfree(o&255); VDPC32=vb; VDPD16=(CHB+q)|((u16)lin[k>>8]<<13)|((w&0xC000)>>3); }
      sig: s++;vb+=0x20000; }while(--n>=0);
    irqon(z); s=(u16*)((u8*)s+sal); vb=v0+0x800000; m=(const u16*)((const u8*)m+dj); if((++row&31)==0){ s-=32*64; vb-=0x10000000; } }while(ny--); }
/* cola de 32 bloques de 4x4 (en PN/PT, 256 bytes: RAM del agua de la fase 6, que aqui no se usa): el juego escribe franjas enteras fuera de pantalla y se pintan poco a poco */
typedef struct {const u16*m; u16 d,rc;} FQ;
#define FQV ((FQ*)0xFF2E00)
extern u16 fqh,fqt,vant,xclr;
extern void fold4(u16*s,const u16*m,u32 fx,u32 row,s32 dx,s32 dj,u32 mitad,u32 vb);
void foldm(u16*s,u32 mitad,u32 w){ u16 o=s-(u16*)A_SHN,v=w; foldblk((o>>6)|mitad,o&63,&v,1,0,0,1,1); }
void foldl(u16*s,u32 w){ u16 o=s-(u16*)A_SHN; bgcell(0,o>>6,o&63,w); }
static void fqone(void){ FQ*q=FQV+(fqt++&31); const u16*m=q->m; u16 d=q->d,row=q->rc>>6,col=q->rc&63; s16 dx=1,dy=4; if(d&0x4000){m+=3;dx=-1;} if(d&0x8000){m+=12;dy=-4;} dy-=dx*4;
  if(col<=60) fold4((u16*)A_SHN+((row&31)<<6)+col,m,d&0xC000,row&31,dx<<1,dy<<1,row&32,VW(0xC000+((row&31)<<7)+(col<<1))); else { dy+=dx*3; for(u16 x=0;x<4;x++,m+=dx) foldblk(row,(col+x)&63,m,dx,dy,d&0xC000,1,4); } }
static void bgput(u16 pl,u16 row,u16 col,u16 w){ if(!fold) bgcell(pl,row,col,w); else foldblk(row&63,col,&w,1,0,0,1,1); }
/* fase 18, sala del jefe: los espejos rotos se dibujan de antemano en las filas 32-63 y no caben junto con lo que ya quedo atras (filas 0-31, columnas 0-31) */
static void bgatras(u16 pl){ u16*s=(u16*)A_SHN+pl*4096; for(u16 y=0;y<32;y++,s+=32){ u16 z=irqoff(); VDPC32=VW(0xC000+(pl<<13)+(y<<7)); for(u16 x=0;x<32;x++,s++){ if(*s&0x2000) chfree(*s&255); *s=0; VDPD16=BGBASE; } irqon(z); } }
static void bgblk(const u16*m,u16 d,u16 pl,u16 row,u16 col){ u16 fx=d&0xC000;
  if(cursec==17&&row>31&&!xclr){ xclr=1; bgatras(pl); }
  if(cursec>=12&&cursec<=14){ for(u16 y=0;y<4;y++) for(u16 x=0;x<4;x++){ u16 w=m[((d&0x8000)?3-y:y)*4+((d&0x4000)?3-x:x)]; bgput(pl,row+y,col+x,w^fx);} return; }
  /* via rapida: si el caracter ya esta en la cache y la celda no cambia de tipo, solo se escribe el nombre */
  const u8*lin=T_SEC[cursec].linb; s16 dx=(d&0x4000)?-1:1,dy=0; if(d&0x4000){m+=3;dy=8;} if(d&0x8000){m+=12;dy-=8;} 
  for(u16 y=0;y<4;y++,m+=dy){ u16 rw=(row+y)&63; u16*sh=(u16*)A_SHN+(pl?4096:0)+(rw<<6); u32 vb=VW(0xC000+(pl<<13)+(rw<<7));
    for(u16 x=0;x<4;x++,m+=dx){ u16 w=*m^fx,k=w&0xfff,c=(col+x)&63; u16*s=sh+c; u16 i=CHH[HK(k)]; while(i&&CHK[i]!=k) i=CHN[i];
      if(i&&((*s&0x2000)||!(*s&0x7ff))){ u16 v=0x2000|(w&0xC000)|(k&0xf00)|i,o=*s; if(o==v) continue; *s=v; if(!CHR[i]++)chlive++; if(o&0x2000)chfree(o&255); w=(CHB+i)|((u16)lin[k>>8]<<13)|((w&0xC000)>>3); u16 z=irqoff(); VDPC32=vb+((u32)(c<<1)<<16); VDPD16=w; irqon(z); }
      else bgcell(pl,rw,c,w); } } }
/* fases 14 y 18: la misma cola, con 16 huecos (el resto de esa RAM es de los objetos girados): reparte entre varios pasos la franja que entra al andar */
static void bqone(void){ FQ*q=FQV+(fqt++&15); bgblk(q->m,q->d,q->rc>>12,q->rc>>6&63,q->rc&63); }
void c_bgm(R*r){ u32 a=r->a[6]&0xffffff; u16 pl=bgt[a>>13&1];
  if(fold){ if(a<0x6BC000||a>=0x6C0000||!(a&0xE00)) return;   /* las 4 primeras filas quedan siempre por encima de la pantalla */
    if((u16)(fqh-fqt)>=32) fqone(); u16 d=(u16)r->d[0]; FQ*q=FQV+(fqh++&31); q->m=(u16*)xl((r->a[4]&0xffffff)+((u32)(d&0x3fff)<<5)); q->d=d; q->rc=((u16)a&0x1f80)>>1|((u16)a&127)>>1; return; } if(!bgon||pl>1||a<0x6BC000||a>=0x6C0000) return; u16 d=(u16)r->d[0]; const u16*m=(u16*)xl((r->a[4]&0xffffff)+((u32)(d&0x3fff)<<5)); u16 row=(a&0x1fff)>>7,col=(a&127)>>1;
  if(cursec==17&&row>31&&VAR(0xcd4)!=6) return;   /* nunca se ve antes de la sala del jefe */
  if((cursec==13||cursec==17)&&VAR(0xca4)==9){ if((u16)(fqh-fqt)>=16) bqone(); { FQ*q=FQV+(fqh++&15); q->m=m; q->d=d; q->rc=pl<<12|row<<6|col; } return; }
  while(fqh!=fqt) bqone();
  bgblk(m,d,pl,row,col); }
/* trap 8: move.w (a3)+,d0 ; trap 9: move.w (d8,a1,d2.w),d0 con a1/a3 virtuales */
void c_t8(R*r){ r->d[0]=(r->d[0]&0xffff0000UL)|*(u16*)xl(r->a[3]); r->a[3]+=2; }
void c_t9(R*r,u32 d8){ r->d[0]=(r->d[0]&0xffff0000UL)|*(u16*)xl(r->a[1]+(s16)r->d[2]+(d8&0xff)); }
/* copia generica: devuelve sin copiar si el destino es memoria de video virtual */
/* bloque de 4 caracteres que se cambia solo en parte (carga sin alinear): se compone en RAM (4 huecos por turno) */
#define MEZ 0xFF6200
extern u16 mezn;
static void mezcla(u16 k,u16 o,u32 p,u16 n){ u32*q=(u32*)(MEZ+((u32)(mezn++&3)<<7)); if((u32)PCGSRC[k]>=0xFF0000) q=(u32*)PCGSRC[k]; const u32*v=(const u32*)PCGSRC[k]; if(v&&v!=q) for(u16 i=0;i<32;i++) q[i]=v[i]; else if(!v) for(u16 i=0;i<32;i++) q[i]=0;
  const u16*w=(const u16*)p; u16*t=(u16*)((u8*)q+o); for(n>>=1;n;n--)*t++=*w++; PCGSRC[k]=(u32)q; SLOTPAL[k]=0xff; if(bgon&&k<64) chdirty(k); }
static void cp(u32 s,u32 d,u32 n){ d&=0xffffff;
  if(d>=0x6B8000&&d<0x6BC000&&(d&0x7f)){ u32 p=xl(s); u16 o=d&0x7f,m=128-o; if(m>n)m=n; mezcla((d-0x6B8000)>>7,o,p,m); n-=m; if(!n) return; d+=m; u16 z=n&0x7f; n-=z; if(z) mezcla((d+n-0x6B8000)>>7,0,p+m+n,z); if(n) cp(p+m,d,n); return; }
  if(d>=0x6B8000&&d<0x6C0000){ u32 p=xl(s); u16 k=(d-0x6B8000)>>7; if(d&0x7f) return; if(bgon&&k>=128&&bgt[(k-128)>>6]<2&&!(cursec==29&&k>=224)){ /* fase 22: la lampara vive en la mitad del mapa que no se ve */ u16 pl=bgt[(k-128)>>6]; const u16*m=(u16*)p; for(u32 o=d&0x1fff;n>=2&&o<0x2000;n-=2,o+=2) bgput(pl,o>>7,(o&127)>>1,*m++); return; } n=(n+127)>>7; u16 m=n>256-k?256-k:n; u32*q=PCGSRC+k; while(m--){ if(*q++==p){p+=128;k++;continue;} PCGSRC[k]=p;SLOTPAL[k]=0xff; if(bgon&&k<64){ chdirty(k); if(vcn){ if(!chbud){k++;break;} } } k++; p+=128;} return; }
  if(d<0xFF0000) return;
  if(d==TMPB) tmpbind=0;
  s=xl(s); if(d==TMPB+0x1000){ if(s<0x400000) tmp2=tmp3=s; if(n>0x1A00) n=0x1A00; }   /* 15592 -> 19592 */
  u8*q=(u8*)d,*w=(u8*)s; if(!((s|d)&1)){ while(n>=4){*(u32*)q=*(u32*)w;q+=4;w+=4;n-=4;} } while(n--)*q++=*w++; }
void c_3954(R*r){ u32 n=(u16)r->d[2]; cp(r->a[3],r->a[4],n); r->a[0]=r->a[3]+n; r->a[1]=r->a[4]+n; r->d[2]=0; }
void c_cp256(R*r){ cp(r->a[0],r->a[1],256); r->a[0]+=256; r->a[1]+=256; }
void c_cp128(R*r){ cp(r->a[0],r->a[1],128); r->a[0]+=128; r->a[1]+=128; }
void c_cp64(R*r){ cp(r->a[0],r->a[1],64); r->a[0]+=64; r->a[1]+=64; }
void c_fill(R*r){ u32 d=r->a[1]&0xffffff,v=r->d[0]; r->a[1]+=256; if(d>=0x6B8000&&d<0x6C0000){u16 k=(d-0x6B8000)>>7; PCGSRC[k]=0;PCGSRC[k+1]=0;SLOTPAL[k]=SLOTPAL[k+1]=0xff;return;} if(d<0xFF0000)return; u32*q=(u32*)d; for(int i=0;i<64;i++)*q++=v; }
static void clm(u16 c){ for(u16 i=0;i<32;i++) TVCHK[c+i]=(u32)T_ZERO; ovn=0; for(u16 i=0;i<256;i++)((u32*)A_OVL)[i]=0; }
void c_clm5(R*r){clm(0xA0);} void c_clm7(R*r){clm(0xE0);}
static void vset(u32 d,u32 n,u32 v){ d&=0xffffff; if(d>=0x600000&&d<0x680000){ for(u32 c=(d-0x600000+0x7ff)>>11,e=(d-0x600000+n*4)>>11;c<e&&c<256;c++)TVCHK[c]=(u32)T_ZERO; ovn=0; for(u16 i=0;i<256;i++)((u32*)A_OVL)[i]=0; return; }
  if(d<0xFF0000) return; if(d>=0xFF5000&&d<0xFF6000){ tmpbind=0; if(d+n*4>0xFF6192) n=(0xFF6192-d)>>2; } u32*q=(u32*)d; while(n--)*q++=v; }
#define CNT(k) ((u32)(u16)r->d[k]+1)
void c_vsA(R*r){ u32 n=CNT(0); vset(r->a[0],n,r->d[1]); r->a[0]+=n*4; r->d[0]|=0xffff; }
void c_vsB(R*r){ u32 n=CNT(1); vset(r->a[1],n,r->d[0]); r->a[1]+=n*4; r->d[1]|=0xffff; }
void c_vsC(R*r){ u32 n=CNT(0); vset(r->a[6],n,r->d[1]); r->a[6]+=n*4; r->d[0]|=0xffff; }
void c_vsD(R*r){ u32 n=CNT(1); vset(r->a[0],n,r->d[0]); r->a[0]+=n*4; r->d[1]|=0xffff; }
/* se llama en cada tick con el cuadro de animacion actual: lo que no quepa hoy se pone al dia en el siguiente */
void c_vcA(R*r){ u32 n=CNT(1); vcn=1; cp(r->a[1],r->a[2],n*4); vcn=0; r->a[1]+=n*4; r->a[2]+=n*4; r->d[1]|=0xffff; }
void c_vcB(R*r){ u32 n=CNT(0); u32 s=r->a[1]&0xffffff,d=r->a[2]&0xffffff;
  if(s>=0x6BC000&&s<0x6C0000&&d>=0x6BC000&&d<0x6C0000){ /* mapa BG copiado sobre si mismo (pared de la fase 6): se lee de la copia en RAM */
    u16 ps=bgt[s>>13&1],pd=bgt[d>>13&1]; if(bgon&&ps<2&&pd<2){ const u16*q=(u16*)A_SHN+ps*4096+((s&0x1fff)>>1); u16 o=(d&0x1fff)>>1; for(u16 i=n*2;i&&o<4096;i--,o++){ u16 v=*q++; bgcell(pd,o>>6,o&63,(v&0x2000)?(v&0xC000)|(CHK[v&255]&0xfff):0); } } r->a[1]+=n*4; r->a[2]+=n*4; r->d[0]|=0xffff; return; }
  cp(r->a[1],r->a[2],n*4); r->a[1]+=n*4; r->a[2]+=n*4; r->d[0]|=0xffff; }
/* limpieza de paginas graficas */
static void clrpage(u16 mask){ u16*s=(u16*)A_SHN,*sm=(u16*)A_SLOTMAP,*rf=(u16*)A_REF,*fr=(u16*)A_FREE;
  for(u16 p=0;p<2;p++) if(mask>>p&1){ u16*q=s+p*4096; for(u16 row=0;row<64;row++){ if((fold||cursec==13)&&row>31){ for(u16 i=0;i<64;i++)*q++=0; continue; } u16 z=irqoff(); 
     for(u16 i=0;i<64;i++,q++){ u16 o=*q; if(o){ *q=0; if(o&0x2000){chfree(o&255);o=0;} o&=0x7ff; if(o){u16 sl=sm[o]; if(sl&&--rf[sl]==0){sm[o]=0;fr[nfree++]=sl;}}}}
     VDPC32=VW(0xC000+(p<<13)+(row<<7)); u32 b=((u32)BGBASE<<16)|BGBASE; for(u16 i=0;i<32;i++)VDPD32=b; irqon(z);} } }
static u16 pmask(u16 v){return v==0xffff?0:v?2:1;}
void c_clr2(R*r){clrpage(pmask(pm0)|pmask(pm1));} void c_clr0(R*r){clrpage(pmask(pm0));} void c_clr1(R*r){clrpage(pmask(pm1));}
static void winclr(u16 row0){ for(u16 y=row0;y<32;y++){u16 z=irqoff(); VDPC32=VW(0xB000+(y<<6)); u32 b=0x80008000UL|((u32)FONTB<<16)|FONTB; for(u16 i=0;i<16;i++)VDPD32=b; irqon(z);} }
void c_txtclr0(R*r){winclr(0);} void c_txtclr4(R*r){winclr(4);}
void c_char(R*r){ u16 o=(u16)r->d[0]; u16 y=o>>10,x=o&127,c=((u16)r->d[1])&0xff; r->d[0]=(r->d[0]&0xffff0000UL)|(u16)(o+1); r->d[1]=(r->d[1]&0xffff0000UL)|(u16)(c<<5);
  if(x<32&&y<32){u16 z=irqoff(); VDPC32=VW(0xB000+(y<<6)+(x<<1)); VDPD16=0x8000|(FONTB+(c<96?c:0)); irqon(z);} }
/* ---- sprites ---- */
/* tabla de colores de una paleta de sprites: la de la version que el juego tenga cargada ahora */
typedef struct{ u32 pc,key; const u8*lut; } ALT; extern const ALT*const T_ALT[];
static const u8*lutspr(u16 pc){ const ALT*a=T_ALT[cursec]; if((s16)a->pc>=0){ u32 k=V32(SH_PAL+0x204+((u32)pc<<5)); for(;(s16)a->pc>=0;a++) if((u16)a->pc==pc&&a->key==k) return a->lut; } return T_SEC[cursec].lut[pc]; }
u16 c_miss(u16 k,u16 pc){ if(!PCGSRC[k]) return 0xffff; u8 ci=SLOTCACHE[k]; if(npq>=NPBUF){sprdrop++;return 0xffff;}
  if(ci==0xff){ u16 i=spclk,n=NCACHE; while(n--){ if(++i>=NCACHE)i=0; if((u16)(frame-CAGE[i])>6)goto ok; }
    n=NCACHE; while(n--){ if(++i>=NCACHE)i=0; if(frame!=CAGE[i])goto ok; } sprdrop++; return 0xffff;
    ok: spclk=i; ci=i; SLOTCACHE[COWNER[ci]]=0xff; COWNER[ci]=k; SLOTCACHE[k]=ci; }
  { u32 p=PCGSRC[k]; if(pc==1&&(p&0x1ffff)<=0x1ff80) PQS[npq]=p; else { u32 b=A_PBUF+((u32)npq<<7); PQS[npq]=b; recolor((u8*)b,(u8*)p,(pc==10&&(cursec<24||cursec>26)&&V32(SH_PAL+0x340)==0x5AD6FFF8UL)?T_LOR[cursec<24?cursec/3:cursec==30?10:cursec-19]:lutspr(pc)); } } /* paleta 10 con los colores de la esfera de fin de fase */ pqd[npq++]=ci; SLOTPAL[k]=pc; return ci; }
extern const u16 T_ATR[]; extern u16 build(const u16*s,const u16*e,const u16*atr); extern void palhalf(const s16*ref,const u16*rgb,u16 n);
static u16 c_xobj(u16 n);
#define CHIS V16(0xFF2D34)
extern const s16 T_YT0[],T_YT1[];
/* la consola solo admite 64 sprites y el original usa hasta 128. Si sobran, se quitan otros distintos cada vez, repartidos y nunca del personaje (paleta 1) */
static void reparte(u16*o,u16*e){ u16 v[128],n=0,muro=cursec==15&&VAR(0xaa4)>=3700; const s16*yt=boxmode?T_YT1:T_YT0; for(;o<e&&n<128;o+=4) if(o[3]&3){ u16 x=o[0]&0x3ff; /* final de la fase 16: el muro ya esta en el fondo; su copia en sprites solo hace falta donde tapa al personaje */ if(muro&&x>=176&&(o[2]>>8&15)==11&&(u16)(x-VAR(0xdaa)+12)>56){ o[3]=0; continue; } if(x&&x<=271&&yt[o[1]&0x3ff]>=0) v[n++]=(u16)(u32)o; }
  if(n<=64) return; u16 q=n-64,st=(u16)(n/q),i=(u16)((u16)(frame*7)%n); while(q--){ u16 k=n; while(k--){ u16*p=(u16*)(0xFF0000UL|v[i]); if((p[2]>>8&15)!=1&&p[3]) break; if(++i>=n) i=0; } ((u16*)(0xFF0000UL|v[i]))[3]=0; i+=st; if(i>=n) i-=n; } }
void c_build(void){ satready=0; /* npq lo vacia c_flush: puede haber subidas pendientes del tick anterior */ frame++; if(V16(RB+0xcb4)>0x1c72+512) reparte((u16*)(RB+0x1c72),(u16*)V32(RB+0xcb2)); u16 n=VAR(0xca4)==7?0:build((u16*)(RB+0x1c72),(u16*)V32(RB+0xcb2),T_ATR+((u16)cursec<<8)); /* 7: escena de entrada, sin fondo */ chbud=10;
  if(cursec==15&&n>36&&VAR(0xcd4)==2&&VAR(0xca4)==9&&VAR(0xaa4)<3700) n=36;   /* sitio para la luna y el tablero que se hunde */
  if(cursec==15&&n&&n<=58&&!boxmode&&VAR(0xca4)==9){ u16*o=SAT+n*4; const u16*q=T_LUS; const u16*c=(u16*)(SH_CRTC+(scA==0?0x18:scA==1?0x20:scA==2?0x40:0x44)); const u16*m=(u16*)0xFF8000+(((c[1]+32)>>3&63)<<6); u16 cx=(c[0]+128)>>3; for(u16 i=0;i<6;i++){ /* tras el marcador no hay fondo que la tape: si debajo hay muro, la parte de arriba de la luna no se pone */ if((s16)q[0]<128+32){ u16 x=cx+((q[3]-256)>>3); if((m[x&63]&0x7ff)&&(m[(x+3)&63]&0x7ff)){ q+=4; continue; } } *o++=*q++; *o++=*q++|(u16)(++n); *o++=*q++; *o++=*q++; } }
  if(n&&!boxmode&&VAR(0xca4)==9) n=c_xobj(n);
  if(n) SAT[n*4-3]&=0xff00; else {SAT[0]=0;SAT[1]=0x500;SAT[2]=0;SAT[3]=0;n=1;}
  nsat=n; satready=1; }
static void dma(u32 s,u16 d,u16 n){ s>>=1; n>>=1; VDPC16=0x8f02; VDPC16=0x9300|(n&255);VDPC16=0x9400|(n>>8);VDPC16=0x9500|(s&255);VDPC16=0x9600|(s>>8&255);VDPC16=0x9700|(s>>16&127); V32(RB+0x2de0)=VW(d)|0x80; VDPC16=V16(RB+0x2de0); VDPC16=V16(RB+0x2de2); }
/* ---- fase 6: agua translucida (paleta tenida desde la linea 192) y jefe. st: 0 nada, 1 subida con la plataforma alejandose, 2 plano A para el jefe */
typedef struct{ u16 st,busy,buf,cur,tgt,left,x,y; const u16*tl; u32 dst; } DRA; extern DRA dra; extern u16 PN[128]; typedef struct{const u16*l,*m;u32 n;} DPOSE; extern const DPOSE T_DRP[]; extern const u8 T_DRT[]; extern const u16 T_DRR[];
extern const u16 T_AGU[]; extern void palagua(const s16*,const u16*,u16*,u32);
static void clrpage(u16 mask);
/* ---- objetos que el original gira por software (arbol, acido, engranajes, puente, guillotina): posturas ya giradas, como sprites */
typedef struct{ const u8*t; const u16*r,*s; u32 n; } XP; typedef struct{ u16 cur,tgt,buf,left,dst,base; const u8*src; const u16*run; } XS;
extern const XP X_arbol[],X_acido[],X_engg[],X_engp[],X_pue[],X_gui[]; extern const u8 X_engb[]; static void up(u32 d,const u16*s,u16 n);
#define XO ((XS*)0xFF2EC0)   /* RAM del agua de la fase 6 y de la cola de las 1 y 3, que en estas fases no se usa */
static void xreq(XS*o,const XP*T,u16 p,u16 b0,u16 b1){ if(o->run||p==o->cur) return; const XP*q=T+p; o->tgt=p; o->base=o->buf?b0:b1; o->src=q->t; o->run=q->r+2; o->left=q->r[0]; o->dst=o->base+q->r[1]; }
static void dma(u32 s,u16 d,u16 n);
static void xup(XS*o,u16 max){ while(o->run&&max){ u16 n=o->left>max?max:o->left; u32 r=(0x20000-((u32)o->src&0x1ffff))>>5; if(n>r) n=r; dma((u32)o->src,o->dst<<5,n<<5); o->src+=n<<5; o->dst+=n; max-=n;
  if(!(o->left-=n)){ if(*o->run){ o->left=o->run[0]; o->dst=o->base+o->run[1]; o->run+=2; } else { o->run=0; o->cur=o->tgt; o->buf^=1; } } } }
/* anade una postura a la tabla de sprites, detras de todo; x,y ya en coordenadas del VDP */
static u16 xdraw(u16 n,const XP*q,u16 base,s16 x,s16 y,u16 flip){ u16*o=SAT+n*4; const u16*s=q->s; for(u16 k=q->n;k--&&n<64;s+=4){ s16 dx=(s16)s[3],yy=y+(s16)s[0]; u16 w=((s[1]>>10&3)+1)<<3; if(flip) dx=128-dx-w; dx+=x; if(dx<=128-(s16)w||dx>=384||yy<=112||yy>=352) continue;
    *o++=yy; *o++=s[1]|++n; *o++=((s[2]+base)^(flip?0x800:0))|cprio; *o++=dx; } return n; }
#define OBJ(o,k) V16(RB+0xe06+(o)*48+(k))
#define SGN9(v) ((s16)((u16)((v)<<7))>>7)
extern const u16 T_CHI[];
#define CHX(s) ((s)==28?0:(s)==30?3:(s)==6?6:9)
#define CHT ((bgon?CHB:BGBASE+NSLOT)-2)
/* 30 chispas con estela: cabeza siempre y, alternando, un punto de la cola (8, 16 o 24 pasos atras) */
static u16 chispas(u16 n){ u8*p=(u8*)TMPB; u16 d=(V16(p+0x42)-4)&0x7c,a=CHT+(T_CHI[CHX(cursec)]<<13)+cprio; CHIS--;
  u16 cu=cursec==28&&VAR(0xaa4)>0x1880,x0=cu?6767-VAR(0xaa4):0; /* el cuadro negro de la galeria: solo se ven por dentro del marco */
  for(u16 c=0;c<(cu?4:2);c++){ u8*q=p; for(u16 i=0;i<30&&n<64;i++,q+=0x90){ u16 e=c?(cu?d-(c<<3):d-((u16)((u16)((u16)(frame+i)%(u16)3)+1)<<5))&0x7c:d; u32 v=*(u32*)(q+0x10+e)-0xCA0000UL; u16 x=(u16)v>>1&511; s16 y=(s32)v>>10; if(x>255||y<=16||y>=256) continue; if(cu&&((u16)(x-x0)>96||y<135||y>198)) continue; u16*o=SAT+n*4; *o++=96+y; *o++=++n; *o++=a+(c!=0&&!cu); *o=128+x; } } return n; }
/* gotas de la fuente (fase 7): 64 particulas de 8 bytes en $1976, en coordenadas de la pagina 0 */
static u16 gotas(u16 n){ s16*p=(s16*)(RB+0x1976); u16 a=CHT+(T_CHI[6]<<13); s16 sx=V16(SH_CRTC+0x18),sy=V16(SH_CRTC+0x1a)+32; CHIS--;
  for(u16 c=0;c<3;c++,p-=256) for(u16 i=0;i<64&&n<64;i++,p+=4){ if(!p[2]) continue; u16 px=p[0],py=p[1]; for(u16 k=c;k;k--){ px-=p[2]<<2; py-=(p[3]-10)<<2; } s16 x=(s16)(((px>>8)-sx)<<7)>>7,y=(s16)(((py>>8)-sy)<<7)>>7; if(x<-2||x>255||y<30||y>223) continue; u16*o=SAT+n*4; *o++=128+y; *o++=++n; *o++=a+(i>>5); *o=128+x; } return n; }
/* nieve de la jefa de la fase 9: h_nieve apunta cada copo en PN (vida, x, y, velocidad); el original tenia 4096, aqui caben 64 y se ven los que quepan */
static u16 nieve(u16 n){ u8*p=(u8*)PN; u16 a=CHT+(T_CHI[9]<<13); for(u16 i=0;i<64;i++,p+=4){ if(!p[0]) continue; if((frame^i)&1){ p[0]--; u16 y=p[2]+p[3]; if(y>223){ p[0]=0; continue; } p[2]=y; } if(n>=64||p[2]<17) continue; u16*o=SAT+n*4; *o++=96+p[2]; *o++=++n; *o++=a+(p[3]&1); *o=128+p[1]; } return n; }
static u16 c_xobj(u16 n){ if(CHIS&&(cursec==28||cursec==30)) return chispas(n); if(CHIS&&cursec==6) return gotas(n); if(cursec==8) return nieve(n); XS*o=XO; u16 n0=n; u16 cam=VAR(0xaa4);
  if(cursec==0){ if(cam<0x100||cam>0x2c0||VAR(0xada)>=2) return n; u16 a=VAR(0xcda); if(a>72)a=72; xreq(o,X_arbol,(a+4)>>3,CHB+136,CHB-120); if(o->cur<10) n=xdraw(n,X_arbol+o->cur,o->buf?CHB-120:CHB+136,128+512-cam,96,0); }
  else if(cursec==3){ if(cam<512&&VAR(0xaa8)>=352) for(u16 i=0;i<59;i++) if(OBJ(i,0)==0x78){ u16 k=OBJ(i,0x1c)>=2; n=xdraw(n,X_acido+k,k?0x5E4:CHB-60,128+320+(OBJ(i,0x20)>>1)-cam,96+576-VAR(0xaa8),0); } }
  else if(cursec==13){ if(cam<296||cam>696) return n; u16 p=(frame>>2)%3; xreq(o,X_engg,p,CHB-188,CHB-188); xreq(o+1,X_engp,p,CHB+191,CHB+191); if(!(o->cur&0x8000)) n=xdraw(n,X_engp,CHB+191,128+632-cam,96+104,0); n=xdraw(n,X_engg,CHB-188,128+560-cam,96+151,0); }
  else if(cursec==15){ if(VAR(0xcd4)!=2) return n; u16 sx=V16(SH_CRTC+0x18);
    for(u16 i=0;i<4;i++){ u16 d=VAR(0xcd8+i*4),y=VAR(0xcda+i*4),a=-d&255; if((!d&&!y)||((a==0||a>100)&&y<=162)){ xclr&=~(1<<i); continue; }
      /* tramos alternos usan juegos de tiles alternos: nunca se hunden mas de dos a la vez */
      u16 t=d>>15,px=(d&0x300)>>1,k=px>>7&1; XS*b=o+k; u16 bs=k?CHB+64:CHB; a=(a+2)>>2; if(a>4)a=4; xreq(b,X_pue,a,bs,bs);
      if(!(xclr>>i&1)){ if(b->run||b->cur!=a) continue; xclr|=1<<i; }   /* hasta que este cargado se queda el tablero fijo */
      /* el juego vuelve a escribir casillas negras: se quitan en cada paso */ for(u16 r=20;r<(t?32:23);r++){ const u16*m=(u16*)0xFF8000+(r<<6)+(px>>3); for(u16 c=0;c<16;c++) if(*m++&0x7ff) cellw(blankw,0x400001+((u32)r<<13)+((u32)((px>>3)+c)<<4)); }
      s16 x=128+SGN9(px-sx),yy=96-40+y; n=xdraw(n,X_pue+b->cur,bs,x,yy,0); if(t) n=xdraw(n,X_pue+5,CHB+128,x+(a<<1)+a,yy,0); }
    if(n>n0&&n0>10){ /* por delante de las grietas, tras el protagonista: en una linea solo caben 256 puntos de sprites y si no desaparece el tablero */ u16 T[4*24],k=n-n0,*q=SAT+n0*4,*e=SAT+n*4; if(k>24)k=24,q=e-96; for(u16 i=0;i<k*4;i++)T[i]=q[i]; while(q>SAT+40){ q-=4;e-=4; e[0]=q[0]; e[1]=(q[1]&0xff00)|(u8)e[1]; e[2]=q[2]; e[3]=q[3]; } for(u16 i=0;i<k;i++,q+=4){ q[0]=T[i*4]; q[1]=(T[i*4+1]&0xff00)|(u8)q[1]; q[2]=T[i*4+2]; q[3]=T[i*4+3]; } } }
  else if(cursec==19){ if(VAR(0xcd4)!=18) return n; u16 a=VAR(0xcda)&255,f=a>128; if(f)a=256-a; u16 p=(u16)(a+3)/(u16)6; if(p>7)p=7; xreq(o,X_gui,p,CHB,CHB+67); if(o->cur<8) n=xdraw(n,X_gui+o->cur,o->buf?CHB+67:CHB,128+SGN9(-V16(SH_CRTC+0x20)),96+SGN9(-V16(SH_CRTC+0x22)),f); }
  return n; }
static const u8 DP[17]={0,1,2,3,4,5,6,7,8,5,4,3,2,1,7,255,255};
void c_dra(void){ VAR(0xada)=0x12; VAR(0xadc)=0x12; pm0=0xffff; VAR(0xaa4)=0x100; VAR(0xaa8)=0; VAR(0x1926)=1; VAR(0xabc)=0x100; VAR(0xac0)=0; VAR(0x1986)=0xf; dra.busy=0;dra.buf=0;dra.cur=255; dra.st=1; }
static void drascr(void){ 
  if(dra.st==1){ s16 h=0x100-VAR(0xad0); dra.x=0xF00; dra.y=-h; if(h<48) return; clrpage(1); u16 z=irqoff(); VDPC32=VW((BGBASE+300)<<5); for(u16 i=0;i<8;i++)VDPD32=0; irqon(z); dra.st=2; }
  dra.x=dra.buf?256:0; dra.y=dra.cur==255?0:256-VAR(0x1982); }
static void drastep(void){ u16 k=VAR(0x1986),p=k<17?DP[k]:255;
  if(p==255){ dra.cur=255; dra.busy=0; return; }
  if(!dra.busy){ if(p==dra.cur) return; dra.busy=1; dra.tgt=p; dra.tl=T_DRP[p].l; dra.left=T_DRP[p].n; dra.dst=(u32)(BGBASE+1+(dra.buf?0:300))<<5; }
  if(dra.left){ u16 n=dra.left>56?56:dra.left; dra.left-=n; VDPC32=VW(dra.dst); dra.dst+=n<<5; const u16*l=dra.tl; dra.tl+=n; do{ const u32*t=(const u32*)(T_DRT+*l++); VDPD32=*t++;VDPD32=*t++;VDPD32=*t++;VDPD32=*t++;VDPD32=*t++;VDPD32=*t++;VDPD32=*t++;VDPD32=*t; }while(--n); return; }
  { u16 b=!dra.buf; const u32*m=(const u32*)T_DRP[dra.tgt].m; u32 a=(BGBASE+(b?300:0))*0x10001UL; for(u16 y=0;y<32;y++){ VDPC32=VW(0xD000+(y<<7)+(b<<6)); for(u16 x=0;x<16;x++)VDPD32=*m+++a; } dra.buf=b; dra.cur=dra.tgt; dra.busy=0; } }
/* salon en llamas (fase 22): 3 de los 4 cuadros de llamas en el plano A y, por cada 16 puntos, la altura que les da el juego ($15472) */
static void llamas(u16 cam){ u16 on=VAR(0xcd4)==21,f=(VAR(0xcac)>>3)&3,c=(u16)-cam; if(f==3) f=1; VDPC32=VW(0xBC00); VDPD16=c; VDPD16=c;
  if(on&&(f+1)!=XO[0].cur){ XO[0].cur=f+1; dma((u32)(T_LLM+f*768),0xC000+26*128,1536); }
  VDPC32=0x40000010UL; const u8*h=(const u8*)(TMPB-0x120)+24+(c&15); for(u16 k=0;k<16;k++,h+=16){ VDPD16=on?32+*h:0; VDPD16=0; } }
void c_flush(void){ const SEC*S=&T_SEC[cursec]; if(cursec==0||cursec==25) VDPC16=(fold==1||(cursec==0&&VAR(0xca4)==9&&VAR(0xcd4)==4))?0x8134:0x8174; /* carga del interior de la fase 1: en negro, como el original */ u16 agua=cursec==5&&VAR(0xca4)>=9&&VAR(0xca4)<=12&&!boxmode; if(agua){ VDPC32=0xC0000000UL; const u32*q=(const u32*)PN; for(u16 i=0;i<32;i++)VDPD32=*q++; } VDPC16=agua?0x8014:0x8004; VDPC16=cursec==29?0x8B04:0x8B00;
  V16(0xA11100)=0x100; while(V16(0xA11100)&0x100); 
  u16 done=satready; if(satready){ dispcnt++; dma(A_SAT,0xB800,nsat<<3); for(u16 i=0;i<npq;i++) dma(PQS[i],(u16)pqd[i]<<7,128); u16 k=npq; npq=0; satready=0; if((cursec==0&&txton)||cursec==13||cursec==15||cursec==19){ k=k<14?28:k<20?12:0; xup(XO,k); xup(XO+1,XO[0].run?0:k); } }
  V16(0xA11100)=0;
  u16 r1=V16(SH_VC+0x10); 
  if(!done&&VAR(0xcae)) goto pal2; { u16 a=scA,b=scB,sw=0; if((!bgon||fold)&&(r1&3)>=2){sw=1;a=1;b=0;}
    VDPC16=0x8200|(sw?0x38:0x30); VDPC16=0x8400|(sw?6:7); u16 crop=boxmode?0:32; static const u8 of[4]={0x18,0x20,0x40,0x44};
    const u16*pa=(u16*)(SH_CRTC+of[a]),*pb=(u16*)(SH_CRTC+of[b]); if(dra.st&&cursec==5){ drascr(); pa=&dra.x; }
    if(txton){ u16 ax=-pa[0],x=VAR(0xaa4),b0=-(VAR(0xcac)&0x1ff),b1=-(x>>2),b2=-(x>>1); for(u16 i=0;i<28;i++){ VDPC32=VW(0xBC00+(i<<5)); VDPD16=ax; VDPD16=i<3?b0:i<11?b1:b2; } VDPC32=0x40000010UL; VDPD16=pa[1]+crop; VDPD16=crop; goto pal; }
    if(cursec==29){ llamas(pb[0]); goto pal; }
    VDPC32=VW(0xBC00); VDPD16=-pa[0]; VDPD16=-pb[0]; VDPC32=0x40000010UL; VDPD16=pa[1]+crop; VDPD16=pb[1]+crop; }
  pal: VDPC16=0x9200|(boxmode?28:4);
  pal2:;
  static const u32 PA[2]={0xC0000000UL,0xC0400000UL}; u16 h=vcnt&1; if(agua){ u16 g=(dra.st?14:30)<<1; palagua((dra.st==2&&VAR(0x1986)<15?(const s16*)T_DRR:S->ref)+(h?32:0),RGBT,PN+(h?32:0),RGBT[V16(SH_PAL+g)>>2]); if(!dra.st) for(const u16*q=T_AGU+64;*q!=0xffff;q+=3) V16((u32)PN+q[0])=((RGBT[V16(SH_PAL+q[1])>>2]+q[2])>>1)&0xEEE; if(dra.st==2) drastep(); return; } VDPC32=PA[h]; palhalf(S->ref+(h?32:0),RGBT,31);
  if(cursec==3||cursec==4) for(const u16*q=T_AGU+(cursec-3)*32;*q!=0xffff;q+=3){ VDPC32=0xC0000000UL|((u32)q[0]<<16); VDPD16=((RGBT[V16(SH_PAL+q[1])>>2]+q[2])>>1)&0xEEE; } }
extern void cellw(u16 w,u32 a5);
static void up(u32 d,const u16*s,u16 n){ while(n){ u16 k=n>128?128:n,z=irqoff(); n-=k; VDPC32=VW(d); d+=k<<1; while(k--)VDPD16=*s++; irqon(z); } }
void c_sec(u16 sec,u16 keep){ const SEC*S=&T_SEC[sec]; clrpage(3); cursec=sec; dra.st=0; { u32*q=(u32*)PN; for(u16 i=0;i<64;i++)*q++=0; } { const u8*l=LAY[sec]; pm0=l[0]>1?0xffff:(u16)l[0]<<13; pm1=l[1]>1?0xffff:(u16)l[1]<<13; bgt[0]=l[2];bgt[1]=l[3];scA=l[4];scB=l[5]; bgon=l[2]<2||l[3]<2||sec==3||sec==4; fold=sec==25?1:sec==2?2:0; foldbw=0xffff; fqh=fqt=0; /* 1: cargando el interior */ cull=fold?0xF0F0:sec==10?0x0303:0; VDPC16=fold?0x8720:0x8700; cprio=sec==15?0x8000:0; for(u16 i=0;i<256;i++){CHK[i]=0xffff;CHR[i]=0;CHN[i]=0;CHH[i]=0;} chlive=0;chclk=0; } tabp=S->tab; tilep=S->tiles; u16*fr=(u16*)A_FREE; 
  for(u16 i=0;i<2048;i++)((u16*)A_SLOTMAP)[i]=0; for(u16 i=0;i<1024;i++)((u16*)A_REF)[i]=0; nfree=0; for(u16 i=(bgon||sec==0||sec==15?NSLOT-256:NSLOT)-(sec==0?120:sec==3?60:sec==13?188:sec==19?256:sec==29?(u16)T_B29N-256:sec==28||sec==30||sec==6||sec==8?2:0)-1;i>0;i--)fr[nfree++]=i;
  for(u16 i=0;i<256;i++){SLOTPAL[i]=0xff;} if(!keep)for(u16 i=0xA0;i<256;i++)if(i<0xD0||i>=0xE0)TVCHK[i]=(u32)T_ZERO; { const u8*f=T_FONT,*l=S->lut[0]; u16 negro=sec==21||sec==29||sec==30; /* marcador opaco: detras asomaban llamas o nubes que en el original quedan tapadas */ for(u16 t=0;t<192;t++){u16 z=irqoff(); VDPC32=VW(FONTB*32+(t<<4)); for(u16 i=0;i<8;i++,f+=2){ u16 v=(l[f[0]]<<8)|l[f[1]]; if(negro){ if(!(v&0xf000)) v|=0x1000; if(!(v&0xf00)) v|=0x100; if(!(v&0xf0)) v|=0x10; if(!(v&15)) v|=1; } VDPD16=v; } irqon(z);} } { u16 i=0; while(i<2048&&(S->tab[i]&0x7ff))i++; blankw=i<2048?i:0xffff; } ovn=0; for(u16 i=0;i<256;i++)((u32*)A_OVL)[i]=0; txton=0; VDPC16=0x8B00;
  CHIS=0; if(sec==28||sec==30||sec==6||sec==8){ const u16*q=T_CHI+1+CHX(sec); u16 b[32]; for(u16 i=0;i<32;i++)b[i]=0; b[0]=b[2]=q[0]; b[16]=b[18]=q[1]; if(sec>=28){ b[0]=b[2]=b[4]=q[0]|q[0]>>4; b[16]=b[18]=b[20]=q[1]|q[1]>>4; } if(sec==8){ b[2]=0; b[16]=q[1]&0xf000; b[18]=0; } up(CHT<<5,b,32); }
  if(sec==29){ nfree=0; XO[0].cur=0; up(481<<5,T_LLT,(u16)T_LLN<<4); }
  if(sec==29) up((1408-(u16)T_B29N)<<5,T_B29T,(u16)T_B29N<<4);
  if(sec==15) up(LUNAT<<5,(const u16*)T_LUT,1280);
  xclr=0; if(sec==0||sec==13||sec==15||sec==19){ XO[0].cur=XO[1].cur=0xffff; }
  if(sec==15) up((CHB+128)<<5,(const u16*)X_pue[5].t,X_pue[5].r[0]<<4);
  if(sec==13) up((CHB-188)<<5,(const u16*)X_engb,188*16);
  if(sec==3){ up((CHB-60)<<5,(const u16*)X_acido[0].t,X_acido[0].r[0]<<4); up(0x5E4<<5,(const u16*)X_acido[1].t,X_acido[1].r[0]<<4); }
  if(sec==3||sec==4){ /* capa gris+morada ya mezclada: 256 tiles en CHB, 128 en las filas 0-31 del plano B (nunca visibles: scroll Y fijo en 256) y mapa de 32x32 repetido */
    const u16*t=(const u16*)(sec==3?T_CT3:T_CT4),*m=sec==3?T_CM3:T_CM4; up(CHB<<5,t,4096); up(0xE000,t+4096,2048);
    for(u16 y=0;y<32;y++,m+=32) for(u16 h=0;h<2;h++){ u16 z=irqoff(); VDPC32=VW(0xF000+(y<<7)+(h<<6)); for(u16 x=0;x<32;x++){ u16 v=m[x],n=v&0x1fff; VDPD16=v==0xffff?BGBASE:(v&0xe000)|(n<256?CHB+n:0x700+n-256); } irqon(z); } } }
/* vuelve a pintar las paginas visibles (mapas horizontales de tiras de 32x256) */
static void redraw(void){ for(u16 p=0;p<2;p++){ u32 b=p?0x670000:0x650000; u16 x=VAR(0x1930+p*4)>>5; for(u16 i=0;i<13;i++,x++){ const u16*m=(u16*)xl(b+((u32)x<<8)); for(u16 r=0;r<32;r++){ const u16*q=m+(r>>2)*16+(r&3)*4; for(u16 c=0;c<4;c++) cellw(q[c],0x400001+((u32)p<<19)+((u32)r<<13)+((u32)(((x&15)<<2)+c)<<4)); } } } }
static void txtdraw(void){ const u16*f=T_TXTT; u16 z=irqoff(); VDPC32=VW(CHB<<5); for(u16 i=T_TXTN;i;i--)VDPD16=*f++; irqon(z); f=T_TXTM; for(u16 y=0;y<64;y++){ if(y==32)f=T_TXTM; z=irqoff(); VDPC32=VW(0xE000+(y<<7)); for(u16 x=0;x<64;x++)VDPD16=CHB+*f++; irqon(z);} VDPC16=0x8B02; txton=1; }
extern const u16 T_CAST[],T_ENG[]; extern const u32 T_ENN; extern const u8 T_ENL[]; extern void s_frame(void); extern void s_play(u16 n); extern void readpad_c(void);
#define SALTO (*(volatile u16*)0xFF9800)
#define PADP (*(volatile u16*)0xFF9802)
#define PADN (*(volatile u16*)0xFF9804)   /* recien pulsados: 1 arriba 2 abajo 4 izq 8 der 0x20 0x40 botones 0x80 START */
static void vb(void){ while(VDPC16&8); while(!(VDPC16&8)); s_frame(); readpad_c(); u16 p=~*(volatile u8*)0xFF2D95&0x6f,n=p&~PADP; PADP=p; if(*(volatile u8*)0xFF2DA2) n|=0x80; PADN=n; if(n&0xe0) SALTO=1; }
/* imagen fija: tiles en 0, mapa en el plano B (E000), con fundidos */
static void pfade(const u16*p,u16 in){ for(u16 f=0;f<36;f++){ vb(); u16 l=f>>2; if(!in)l=8-l; VDPC32=0xC0000000UL; for(u16 i=0;i<64;i++){ u16 c=p[i],r=0; for(u16 k=1;k<16;k+=4){ u16 v=c>>k&7; v=(u16)(v*l)>>3; r|=v<<k; } VDPD16=r; } } }
static void vclr(void){ VDPC32=0x40000000UL; for(u32 i=0;i<16384;i++)VDPD32=0; }
/* imagenes comprimidas (tools/intro.py): LZSS con ventana de 4 KB en la RAM de los planos, que aqui no se usa. A la VRAM o a RAM */
typedef struct{ const u8*t,*m; const u16*p; u32 n; } IMG; extern const IMG T_IMG[]; enum{ I_LOGO,I_VELAS,I_COL,I_GRUPO,I_ALTAR,I_RAYO,I_CAST,I_TIT,I_END };
static u16 INTB(void){ return *(volatile u8*)0xFF2DA2; }
static void unlz(const u8*s,u16*o,u16 nw){ u8*w=(u8*)0xFF8000; u16 i=0,acc=0,par=0; for(;;){ u8 f=*s++; for(u16 b=0;b<8;b++,f<<=1){ u16 l=1,j=0,lit=f&0x80; u8 c=0; if(lit) c=*s++; else { u16 v=*(const volatile u8*)s++; v=v<<8|*(const volatile u8*)s++; l=(v&15)+3; j=i-(v>>4)-1; }
    while(l--){ if(!lit) c=w[j++&4095]; w[i++&4095]=c; acc=acc<<8|c; if((par^=1)==0){ if(o)*o++=acc; else VDPD16=acc; if(!--nw) return; } } } } }
#define PMAP ((u16*)0xFF9000)
static void ppal(const u16*p,u16 l){ VDPC32=0xC0000000UL; for(u16 i=0;i<64;i++){ u16 c=p[i],r=0; for(u16 k=1;k<16;k+=4){ u16 v=c>>k&7; v=l<=8?(u16)(v*l)>>3:(u16)(v+((u16)((u16)(7-v)*(u16)(l-8))>>3)); r|=v<<k; } VDPD16=r; } }
static void pic(u16 q,u16 in){ const IMG*I=T_IMG+q; VDPC16=0x8134; VDPC16=0x8F02; vclr(); VDPC32=0x40000010UL; VDPD32=0;
  VDPC32=0xC0000000UL; for(u16 i=0;i<64;i++)VDPD16=0; unlz(I->m,PMAP,896); VDPC32=0x40000000UL; unlz(I->t,0,(u16)(I->n>>1));
  const u16*m=PMAP; for(u16 y=0;y<28;y++){ VDPC32=0x60000003UL+((u32)y<<23); for(u16 x=0;x<32;x++) VDPD16=*m++; }
  VDPC16=0x9200; VDPC16=0x8230; VDPC16=0x8407; VDPC16=0x8B00; VDPC16=0x8174; if(in) pfade(I->p,1); }
void c_sec(u16 sec,u16 keep);
static void ending(void){ u16 z=irqoff(); s_play(0xFD); s_play(0xBF); pic(I_CAST,1); u16 t=0;
  /* el castillo se hunde: listas de casillas que cambian */ { const u16*q=T_CAST; while(*q!=0xffff){ while(t<*q){ vb(); t++; } q++; u16 c=*q++; while(c--){ u16 e=*q++; e=(u16)((e&0x3e0)<<1)|(e&31); VDPC32=0x60000003UL+((u32)e<<17); VDPD16=*q++; } } for(u16 k=0;k<30;k++){ vb(); t++; } pfade(T_IMG[I_CAST].p,0); t+=36; }
  pic(I_END,1); t+=60; const u16*g=T_ENG; u16 n=T_ENN; 
  while(n){ vb(); t++; if(t<*g) continue; g++; n--; VDPC32=VW(0x5000); u16 c=0; /* letras: 1bpp -> color 15 de la paleta 0 */
    for(u16 i=0;i<416;i++) if(g[i]&&c<440){ const u8*q=T_ENL+((u32)g[i]<<3); for(u16 y=0;y<8;y++){ u8 b=q[y]; u32 v=0; for(u16 x=0;x<8;x++,b<<=1) v=v<<4|(b&0x80?15:0); VDPD32=v; } c++; }
    c=0; for(u16 y=0;y<13;y++){ VDPC32=0x40000003UL+((u32)y<<23); for(u16 x=0;x<32;x++) VDPD16=*g++&&c<440?0x280+c++:0; } }
  for(;t<4880;t++) vb(); s_play(0xFF); pfade(T_IMG[I_END].p,0); for(t=0;t<60;t++)vb(); VDPC16=0x8134; vclr(); VDPC16=0x8174; VDPC16=0x9204; VDPC16=0x8F02; c_sec(0,1); VAR(0xcd4)=0; VAR(0xcd6)=0; VAR(0xca6)=3; irqon(z); }
/* fase 5: la pared azul del final va en BG0, que corre el doble que el fondo; se cambian las columnas del plano B segun llega */
#define MUR ((u8*)0xFF2E80)
static void c_muro(void){ u16 x0=V16(SH_SPC),x1=V16(SH_SPC+4),lim=3; s16 b=1770-x0,x=-(x1&7); u16 c=x1>>3; for(u16 i=0;i<33&&lim;i++,c++,x+=8){ u16 k=c&63,w=x>=b; if(MUR[k]==w) continue; MUR[k]=w; lim--;
  const u16*m=T_CM4+(w?1024:0)+(k&31); u16 z=irqoff(); VDPC16=0x8F80; VDPC32=VW(0xF000+(k<<1)); for(u16 y=0;y<32;y++,m+=32){ u16 v=*m,n=v&0x1fff; VDPD16=v==0xffff?BGBASE:(v&0xe000)|(n<256?CHB+n:0x700+n-256); } VDPC16=0x8F02; irqon(z); } }
/* celdas que pidieron tile sin haber huecos (al recargar una sala): cuando los hay se rellenan */
extern u16 fixpos,fixaf,stant; extern void cellfix(u32 o);
static void repasa(u16 n){ if(allocfail!=fixaf){ fixaf=allocfail; fixpos=0x2000; } if(!fixpos||!nfree) return; const u16*sh=(u16*)0xFF8000,*sm=(u16*)A_SLOTMAP;
  for(;n&&fixpos;n--){ u16 e=sh[--fixpos],t=e&0x7ff; if(!t||(e&0x2000)||sm[t]||(cursec==13&&(fixpos&0x800))) continue; cellfix((u32)fixpos<<1); if(allocfail!=fixaf){ fixaf=allocfail; return; } } }
/* cruza una puerta: d = la que sea. Los portones (1, 2, 14 y 22) pasan de fase sin fundido */
extern u16 redib;
void c_sala(u32 d){ u16 sec=VAR(0xd06); while(sec>=24)sec-=24; { static const u8 V[]={15,27,20,28,29,29,35,30,36,30,0}; /* salas con decorado propio */ for(const u8*q=V;*q;q+=2) if(d==*q){ sec=q[1]; break; } } if(sec==10) cull=0; /* tras una puerta la camara puede quedar arriba */ if(!sec||sec==cursec) return; u16 porton=d==1||d==2||d==14||d==22; if(porton) VDPC16=0x8134; c_sec(sec,1); redib=porton; }
void c_tick(void){ u16 st=VAR(0xca4); if(st<=2){ __asm__ volatile("jmp _start"); } if(st==13&&VAR(0xca6)<3) ending(); boxmode=!(st==8||st==9||st==7||st==10||st==11); if(st==11&&VAR(0xca6)==2&&cursec!=26){ c_sec(26,1); TVCHK[0xA0]=(u32)T_ZERO; } u16 sec=VAR(0xd06); while(sec>=24)sec-=24; if(st==7&&sec==0) sec=24; if(sec!=cursec&&(st==6||st==7||st==8)) c_sec(sec,1); else if(st==8&&(stant==9||stant==10)&&!fold){ if(sec==3||sec==4) c_sec(sec,1); else clrpage(3); }   /* se recarga la misma fase (muerte): fuera el dibujo viejo, que ocupa los huecos */
  stant=st;
  if(fold){ u16 n=fqh-fqt; u16 tarde=(u16)(vcnt-vant)>1; n=n>24?2:tarde?n>16:n>16?2:n?1:0; while(n--) fqone(); } else { u16 n=fqh-fqt,tarde=(u16)(vcnt-vant)>1; if(n&&(!tarde||n>10||st!=9)){ if(n>12&&st==9) bqone(); bqone(); } } vant=vcnt; if(fold==1&&VAR(0xada)==2) fold=2; if(cursec==0&&st==9&&VAR(0xada)>=2) c_sec(25,1); /* interior de la fase 1: en cuanto empieza el cambio, antes de que el juego lo dibuje */
  if(!fold) repasa(st==9?192:1024);
  if(cursec==4&&st==9) c_muro();
  if(cursec==0&&st==9){ if(!txton) txtdraw(); } }
static const u16 vregs[]={0x8004,0x8174,0x8230,0x832C,0x8407,0x855C,0x8600,0x8700,0x8800,0x8900,0x8ABF,0x8B00,0x8C00,0x8D2F,0x8E00,0x8F02,0x9011,0x9100,0x9204};
#define TSTF (*(volatile u16*)0xFF2DEE)
extern const u16 T_SEL[]; extern const u8 T_SND[],T_FONT[];
static void selec(u16 op){ const u16*q=T_SEL+(op?112:0); for(u16 i=0;i<56;i++){ u16 e=*q++; e=(u16)((e&0x3e0)<<1)|(e&31); VDPC32=0x60000003UL+((u32)e<<17); VDPD16=*q++; } }
/* prueba de sonido: nombres y numeros de la tabla del juego */
static void txt(u16 x,u16 y,const u8*s,u16 n){ VDPC32=0x60000003UL+((u32)y<<23)+((u32)x<<17); while(n--){ u8 c=*s++; VDPD16=c==' '?0:c>='a'&&c<='z'?c-'a'+0x34:c>='A'&&c<='Z'?c-'A'+11:c>='0'&&c<='9'?c-'0'+1:c=='!'?0x4e:c=='-'?0x50:c=='>'?0x51:0; } }
static void sonido(void){ u16 n=0,fila=0; vb(); VDPC16=0x8134; vclr(); VDPC32=0x40000000UL; { const u16*f=(const u16*)T_FONT; for(u16 i=0;i<1536;i++) VDPD16=*f++; }
  VDPC32=0xC0000000UL; VDPD16=0; for(u16 i=1;i<16;i++){ u16 l=i>>1; VDPD16=l<<9|l<<5|l<<1; } VDPC16=0x8174; txt(8,4,(const u8*)"SOUND TEST MODE",15); txt(6,8,(const u8*)"MUSIC",5); txt(6,13,(const u8*)"EXIT",4);
  for(;;){ u8 d[2]; d[0]='0'+(n>=10); d[1]='0'+(n>=10?n-10:n); vb(); txt(13,8,d,2); txt(8,10,T_SND+(n<<5)+1,22); txt(4,8,(const u8*)(fila?" ":">"),1); txt(4,13,(const u8*)(fila?">":" "),1);
    u16 p=PADN; if(p&3) fila^=1; if(!fila){ if(p&8) n=(n+1)&15; if(p&4) n=(n-1)&15; if(p&0xe0){ s_play(0xFD); if(n) s_play(T_SND[n<<5]); } } else if(p&0xe0){ s_play(0xFD); return; } } }
static u16 title(void){ if(TSTF==0x5A5A) return 6;
  /* introduccion: logo, pasillo, altar, rayo y destello; cualquier boton la salta */
  static const u16 ES[][2]={{I_LOGO,200},{I_VELAS,200},{I_COL,230},{I_GRUPO,300},{I_ALTAR,300},{I_RAYO,60}}; u16 todo=1; SALTO=0;
  s_play(0xC4); for(u16 k=0;k<6;k++){ if(k==1) s_play(0xBE); pic(ES[k][0],k<5); if(k==5) ppal(T_IMG[I_RAYO].p,8); for(u16 f=0;f<ES[k][1];f++){ vb(); if(SALTO||TSTF==0x5A5A){ todo=0; break; } } if(!todo) break; if(k<4) pfade(T_IMG[ES[k][0]].p,0); }
  if(todo){ for(u16 l=8;l<=16;l++){ for(u16 f=0;f<4;f++)vb(); ppal(T_IMG[I_RAYO].p,l); } for(u16 f=0;f<40;f++)vb(); } else { s_play(0xFD); s_play(0xB9); for(u16 f=0;INTB()&&f<60;f++) vb(); }
  for(;;){ pic(I_TIT,1); u16 op=0; vb(); PADN=0;
    while(TSTF!=0x5A5A){ if(PADN&3){ op^=1; s_play(0x16); selec(op); } if(PADN&0xe0) break; vb(); }
    if(!op||TSTF==0x5A5A) break; s_play(0xFD); sonido(); s_play(0xB9); }
  s_play(0xFD); s_play(0x15); if(TSTF!=0x5A5A) for(u16 f=0;f<40;f++) vb(); 
  VDPC32=0xC0000000UL; for(u16 i=0;i<64;i++)VDPD16=0; VDPC32=0x40000000UL; for(u32 i=0;i<16384;i++)VDPD32=0; VDPC16=0x9204; return TSTF==0x5A5A?6:4; }
void c_init(void){ for(u16 i=0;i<19;i++)VDPC16=vregs[i]; VDPC16=0x8134;
  VDPC32=0x40000000UL; for(u32 i=0;i<16384;i++)VDPD32=0;
  VDPC32=0x40000010UL; for(u16 i=0;i<40;i++)VDPD16=0;
  blkcopy((void*)RB,T_BOOTV,0x2c74);
  for(u16 i=0;i<256;i++){SLOTCACHE[i]=0xff;SLOTPAL[i]=0xff;PCGSRC[i]=(u32)(i==64?T_PCG0:T_ZERO);} for(u16 i=0;i<16;i++){TVCHK[0x90+i]=(u32)T_TV48+((u32)i<<11);TVCHK[0xD0+i]=(u32)T_TV68+((u32)i<<11);}  for(u16 i=0;i<NCACHE;i++){COWNER[i]=i;CAGE[i]=0;} frame=300;
  {extern void s_init(void); s_init();} { u16 t=title(); VDPC16=0x8134; VAR(0xca4)=t; } VAR(0xcae)=0;VAR(0xca6)=0;VAR(0xd06)=startsec; cursec=0xffff; winclr(0); c_sec(startsec,0); VDPC16=0x8174; }
