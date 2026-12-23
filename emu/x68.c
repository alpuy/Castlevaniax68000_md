// X68000 HLE minimo para DRA.X: Musashi + CRTC/VC/sprites/texto/GVRAM + DOS/IOCS por software
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <strings.h>
#include <dirent.h>
#include "Musashi/m68k.h"
typedef unsigned char u8; typedef unsigned short u16; typedef unsigned int u32; typedef unsigned long long u64_t_;
#define RAMSZ 0x200000
u8 ram[RAMSZ], gv[0x80000], tv[0x80000], spr[0x10000], io_vc[0x700], crtc[0x40];
u8 mfp[0x40]; u32 fb[256*256]; u8 touchW[RAMSZ],touchR[RAMSZ]; int track;
u16 joy=0xffff; u8 keyb[16]; int line_; u32 frame_; int hblank_pol; 
char dirA[512],dirB[512]; int logl=1;
#define HLE 0xfe0000
#define LOAD 0x20000
u32 wpc[8][0x50000/2]; 
static int regn(u32 a){return a>=0xc00000&&a<0xe00000?0:a>=0xe00000&&a<0xe80000?1:a>=0xeb8000&&a<0xec0000?2:a>=0xeb0000&&a<0xeb8000?3:a>=0xe80000&&a<0xe80030?4:a>=0xe82000&&a<0xe82200?5:a>=0xe82200&&a<0xe82400?6:a>=0xe82400&&a<0xe82700?7:-1;}
extern unsigned ppc_();
#define WL(a) {int r_=regn(a); if(r_>=0){u32 p_=ppc_()-0x20000; if(p_<0x50000)wpc[r_][p_/2]++;}}
static int rcopy; u32 acc[0x28000]; u32 pcnow; u8 ramw[0x44000];
static int areg(u32 a){ if(a>=0xe00000&&a<0xe80000){u32 o=(a-0xe00000); return o<0x10000?-1:o<0x48000?4:o<0x50000?5:o<0x6e000?6:o<0x70000?7:o<0x80000?8:-1;}
 if(a>=0x20000+0x4664a+0x2c72&&a<0x20000+0x4664a+0x43b92){u32 o=a-0x6664a; return o<0x15592?0:o<0x19592?1:o<0x25d92?2:o<0x42f00?3:-1;} return -1;}
u8 textw[0x48000]; u8 tvR[0x30000]; u8 blkT[0x800]; /* tiles que dibujan los trozos sueltos de 32x32 (0x2852e) y de 8x8 (0x9576) */
static void ac(u32 a,int w){ { u32 t_=(a&0xffffff)-0xe50000; if(!w&&t_<0x30000) tvR[t_]=1; } if(w&&a>=0x20000&&a<0x20000+0x4664a)textw[a-0x20000]=1; int r=areg(a&0xffffff); if(r<0)return; u32 p=pcnow-0x20000; if(p<0x50000)acc[p/2]|=1u<<(r*2+w); if(w&&r<4&&!(p>=0x3d632&&p<0x3d698))ramw[a-0x6664a]=1;}
static u8 pendA,pendB; int tdrun; int tdcount;
u32 wlog[1<<16][3]; int nw; int sndq[4096],nsnd;
u32 unk; u8 savebuf[48]; int saveon;
static u16 lineregs[256][16];
static u32 rd8(u32 a){a&=0xffffff; if((a&0xfffff1)==0xe8a011||(a&0xfffff1)==0xe8a001){u32 r_=a&0x1f; return r_==0x13?2:r_==0x15?1:0;} /* reloj: siempre diciembre (la galeria de la fase 21 mira el mes) */
 if(a<RAMSZ){if(track)touchR[a]=1;return ram[a];}
 if(a>=0xc00000&&a<0xe00000){ // GVRAM
  int col=crtc[0x28]&3; u32 o=a-0xc00000; u32 w=(o&0x7ffff)>>1; int pg=o>>19; u16 v=gv[w*2]<<8|gv[w*2+1];
  if(crtc[0x28]&4){ return 0;}
  if(!(a&1)&&col!=3) return 0;
  if(col==0) return v>>(pg*4)&15; if(col==1) return pg<2?(v>>(pg*8)&255):0; return a&1?v&255:v>>8;}
 if(a>=0xe00000&&a<0xe80000) return tv[a-0xe00000];
 if(a>=0xe80000&&a<0xe80030) return crtc[a-0xe80000];
 if(a>=0xe82000&&a<0xe82700) return io_vc[a-0xe82000];
 if(a>=0xe88000&&a<0xe88040){int r=a&0x3f; if(r==1){ int v=0x2f; int l=line_; int vb=(crtc[0xc]<<8|crtc[0xd]),ve=(crtc[0xe]<<8|crtc[0xf]);
    if(l>=vb&&l<ve) v|=0x10; if(l!=(crtc[0x12]<<8|crtc[0x13])) v|=0x40; hblank_pol^=1; if(hblank_pol) v|=0x80; v|=0; return v;} if(r==0xb)return pendA; if(r==0xd)return pendB; return mfp[r];}
 if(a>=0xeb0000&&a<0xec0000) return spr[a-0xeb0000];
 if(a>=HLE&&a<HLE+0x2000) return a&1?((a>=HLE+0x500&&a<HLE+0x540)?0x73:0x75):0x4e;
 if(a==0xe80481) return 0;
 if(unk++<200&&logl) fprintf(stderr,"R? %06x pc %x\n",a,m68k_get_reg(0,M68K_REG_PPC)-LOAD); return 0xff;}
static void wr8(u32 a,u32 v){a&=0xffffff;v&=255;
 if(a<RAMSZ){if(track)touchW[a]=1; ram[a]=v;return;}
 if(a>=0xe00000&&a<0xe80000){ if(crtc[0x2a]&1){ // R21 acceso simultaneo
    u32 o=(a-0xe00000)&0x1ffff; u8 m=(crtc[0x2a]&2)?(crtc[0x2e +(a&1)]):0; for(int p=0;p<4;p++) if(crtc[0x2b]>>(4+p)&1) tv[p*0x20000+o]=(tv[p*0x20000+o]&m)|(v&~m);}
    else {u8 m=(crtc[0x2a]&2)?(crtc[0x2e +(a&1)]):0; tv[a-0xe00000]=(tv[a-0xe00000]&m)|(v&~m);} return;}
 if(a>=0xe80000&&a<0xe80030){crtc[a-0xe80000]=v;return;}
 if(a==0xe80481){ rcopy=v&8; if(0){ // copia raster texto
    int s=crtc[0x2c],d=crtc[0x2d]; for(int p=0;p<4;p++) if(crtc[0x2b]>>p&1) memmove(tv+p*0x20000+d*512,tv+p*0x20000+s*512,512);} 
    if(v&2) {for(int i=0;i<0x80000;i+=2){int pg=crtc[0x2b]; if(pg&3)gv[i+1]&=(pg&1?0xf0:0xff)&(pg&2?0x0f:0xff); if(pg&12)gv[i]&=(pg&4?0xf0:0xff)&(pg&8?0x0f:0xff);}} return;}
 if(a==0xe80480) return;
 if(a>=0xe82000&&a<0xe82700){io_vc[a-0xe82000]=v;return;}
 if(a>=0xe88000&&a<0xe88040){int r=a&0x3f; if(r==0xb){pendA&=v;return;} if(r==0xd){pendB&=v;return;} mfp[r]=v; if(r==7)pendA&=v; if(r==9)pendB&=v; if(r==0x1d){tdrun=v&7;tdcount=1;} return;}
 if(a>=0xeb0000&&a<0xec0000){spr[a-0xeb0000]=v;return;}
 if(a>=0xc00000&&a<0xe00000) return;
 if(unk++<200&&logl) fprintf(stderr,"W? %06x=%02x pc %x\n",a,v,m68k_get_reg(0,M68K_REG_PPC)-LOAD);}
static void gw16(u32 a,u16 v){ int col=crtc[0x28]&3; u32 o=a-0xc00000; u32 w=(o&0x7fffe); int pg=o>>19; u16 c=gv[w]<<8|gv[w+1];
  if(col==0){int s=pg*4; c=(c&~(15<<s))|((v&15)<<s);} else if(col==1){ if(pg<2){int s=pg*8; c=(c&~(255<<s))|((v&255)<<s);} } else c=v; gv[w]=c>>8;gv[w+1]=c;}
unsigned m68k_read_memory_8(unsigned a){ if(track)ac(a,0);return rd8(a);}
unsigned m68k_read_memory_16(unsigned a){ if(track)ac(a,0);a&=0xffffff; if(track==2&&((pcnow>=0x4852e&&pcnow<0x485c2)||pcnow==0x29576)&&!(a>=0x48500&&a<0x48600)&&!(a>=0x29570&&a<0x29580)){u16 v_=rd8(a)<<8|rd8(a+1); blkT[v_&0x7ff]=1;} if(a<RAMSZ-1&&track!=1)return ram[a]<<8|ram[a+1]; return rd8(a)<<8|rd8(a+1);}
unsigned m68k_read_memory_32(unsigned a){return m68k_read_memory_16(a)<<16|m68k_read_memory_16(a+2);}
unsigned ppc_(){return m68k_get_reg(0,M68K_REG_PPC);}
void m68k_write_memory_8(unsigned a,unsigned v){ if(track)ac(a,1);a&=0xffffff; WL(a); if(a>=0xc00000&&a<0xe00000){ if(a&1)gw16(a&~1,v);return;} wr8(a,v);}
void m68k_write_memory_16(unsigned a,unsigned v){ if(track)ac(a,1);a&=0xffffff; WL(a); if(a>=0xc00000&&a<0xe00000){gw16(a,v);return;} wr8(a,v>>8);wr8(a+1,v);}
void m68k_write_memory_32(unsigned a,unsigned v){m68k_write_memory_16(a,v>>16);m68k_write_memory_16(a+2,v&0xffff);}
unsigned m68k_read_disassembler_16(unsigned a){return m68k_read_memory_16(a);}
unsigned m68k_read_disassembler_32(unsigned a){return m68k_read_memory_32(a);}
#define D(n) m68k_get_reg(0,M68K_REG_D0+(n))
#define A(n) m68k_get_reg(0,M68K_REG_A0+(n))
#define r16 m68k_read_memory_16
#define r32 m68k_read_memory_32
static void w32(u32 a,u32 v){m68k_write_memory_32(a,v);}
static void setd0(u32 v){m68k_set_reg(M68K_REG_D0,v);}
static FILE*fh[32]; static u32 brk_;
static FILE* opn(const char*n,const char*mode,int*size){ char b[64];int j=0; const char*p=n; if(p[1]==':')p+=2; if(*p=='\\')p++; while(*p&&*p!=' '&&j<60)b[j++]=*p++; b[j]=0;
  for(int k=0;k<2;k++){ char*d=k?dirB:dirA; DIR*x=opendir(d); struct dirent*e; while(x&&(e=readdir(x))) if(!strcasecmp(e->d_name,b)){ char f[1024]; snprintf(f,1024,"%s/%s",d,e->d_name); closedir(x); FILE*q=fopen(f,"rb"); if(size){fseek(q,0,2);*size=ftell(q);fseek(q,0,0);} return q;} if(x)closedir(x);} return 0;}
static void rdstr(u32 a,char*o){int i=0; while(i<100&&(o[i]=ram[a+i]))i++; o[100-1]=0; o[i<99?i:99]=0;}
static void dos(int fn,u32 sp){ char s[128]; u32 r=0;
 switch(fn){
  case 0x4e:{int sz; rdstr(r32(sp+4),s); FILE*f=opn(s,"rb",&sz); if(f){fclose(f); w32(r32(sp)+0x1a,sz); r=0;} else r=-2; if(logl)fprintf(stderr,"FILES %s -> %d\n",s,r?-2:sz);break;}
  case 0x3d:{rdstr(r32(sp),s); FILE*f=opn(s,"rb",0); if(!f){r=-2;break;} int i=5;while(fh[i])i++; fh[i]=f;r=i;break;}
  case 0x3f:{int h=r16(sp);u32 b=r32(sp+2),n=r32(sp+6); if(track){} r=fread(ram+b,1,n<RAMSZ-b?n:RAMSZ-b,fh[h]); if(saveon&&r==48)memcpy(ram+b,savebuf,48); if(logl)fprintf(stderr,"READ -> %06x %x (bss+%x) frame %u\n",b,r,b-LOAD-0x4664a,frame_); break;}
  case 0x3e:{int h=r16(sp); fclose(fh[h]);fh[h]=0;break;}
  case 0x33: r=0;break; case 0x32: r=-15;break;
  case 0x40: r=r32(sp+6); if(r==48){memcpy(savebuf,ram+r32(sp+2),48);saveon=1;} if(logl)fprintf(stderr,"WRITE %x\n",r);break;
  default: if(logl)fprintf(stderr,"DOS %02x sp %x pc %x\n",fn,sp,r32(m68k_get_reg(0,M68K_REG_SP)+2)-LOAD);
 } setd0(r);}
static void vec(int v,u32 a){ram[v*4]=a>>24;ram[v*4+1]=a>>16;ram[v*4+2]=a>>8;ram[v*4+3]=a;}
static void iocs(int n){ u32 d1=D(1),a1=A(1); u32 r=0;
 switch(n){
  case 4: r=keyb[d1&15];break;
  case 0x4e: r=2;break; case 0x4f:break;
  case 0x3b: r=(d1&0xffff)?0xff:joy&0xff;break;
  case 0x10:{ static const u8 t[]={0,0x2d,0,4,0,6,0,0x26,2,0x37,0,5,0,0x28,2,0x28,0,0x1b}; memcpy(crtc,t,18); crtc[0x28]=1;crtc[0x29]=0x10; io_vc[0x401]=1; io_vc[0x500]=0x21;io_vc[0x501]=0xe4; break;}
  case 0x6c: if(!a1){mfp[7]&=~0x20;pendA&=~0x20;} else {vec(0x4d,a1);mfp[7]|=0x20;mfp[0x13]|=0x20;} break;
  case 0x6b: if(!a1){mfp[9]&=~0x10;tdrun=0;} else {vec(0x44,a1);mfp[9]|=0x10;mfp[0x15]|=0x10;mfp[0x1d]|=1;tdrun=1;tdcount=1;} break;
  case 0x6d: if(!a1){mfp[7]&=~0x40;pendA&=~0x40;} else {vec(0x4e,a1);mfp[7]|=0x40;mfp[0x13]|=0x40;crtc[0x12]=d1>>8;crtc[0x13]=d1;} break;
  case 0x6e: if(!a1){mfp[7]&=~0x80;pendA&=~0x80;} else {vec(0x4f,a1);mfp[7]|=0x80;mfp[0x13]|=0x80;} break;
  case 0x80: {int v=d1&0xffff; if(v<0x200){r=r32(v*4);vec(v,a1);} break;}
  case 0x90: memset(gv,0,sizeof gv);break;
  case 0xc0: memset(spr,0,sizeof spr);break; case 0xc1: spr[0x808]|=2;break; case 0xaf: case 0x2f:break;
  default: if(logl)fprintf(stderr,"IOCS %02x d1 %x\n",n,d1);
 } setd0(r);}
u32 bp[64];int nbp; u32 bphit[64]; u32 *prof;

u32 vmap[2][4096]; u32 cellw; u8 bpt[0x50000/2]; u32 blog[1<<16][10]; u32 nblog; u64_t_ cyc_logic; 
u32 lg_t0; u64_t_ cyc_total; int in_logic; u32 logic_max, logic_last;
void hook(unsigned pc){ pcnow=pc;
 if(pc>=LOAD&&pc<LOAD+0x50000){ u32 q=pc-LOAD;
  if(q==0x2860e){u32 a5=m68k_get_reg(0,M68K_REG_A5)&0xffffff; if(a5>=0xc00000&&a5<0xd00000){u32 o=a5-0xc00000; int pg=o>>19; o&=0x7ffff; int cy=o>>13,cx=(o&1023)>>4; vmap[pg][cy*64+cx]=(m68k_get_reg(0,M68K_REG_A3)-0xe00000)<<14&0xffff0000|(D(0)&0xffff); cellw++;}}
  if(bpt[q/2]&&nblog<65536){u32*b=blog[nblog++]; b[0]=q;b[1]=frame_;b[2]=D(0);b[3]=q==0x239da?D(7):D(1);b[4]=A(0);b[5]=A(1);b[6]=A(3);b[7]=A(4);b[8]=A(5);b[9]=A(6);}
  if(q==0x1814){lg_t0=line_*317+317-m68k_cycles_remaining();} if(q==0x18d8){u32 t=line_*317+317-m68k_cycles_remaining(); logic_last=t>=lg_t0?t-lg_t0:t+180056-lg_t0; if(logic_last>logic_max)logic_max=logic_last;}
 } if(prof&&pc<RAMSZ)prof[pc>>1]++;
 if(pc<HLE) return; u32 k=pc-HLE; u32 sp=m68k_get_reg(0,M68K_REG_SP);
 if(k<0x400){iocs(k/2);return;}
 if(k==0x1000){ if(logl)fprintf(stderr,"EXC sin vector pc %x sr %x f%u\n",r32(sp+2)-LOAD,r16(sp),frame_); return;}
 if(k==0x500){ // line F
   u32 p=r32(sp+2); int sr=r16(sp); int op=r16(p); w32(sp+2,p+2); 
   u32 us= sp+6; dos(op&255,us); return;}
 if(k==0x510){ iocs(D(0)&255); return;}
 if(k==0x520){ int d0=D(0)&0xffff; if(nsnd<4096){sndq[nsnd++]=d0|(frame_<<16);} setd0(0); return;}
}
static void vb(u32 a,u32 h){ // rutina: rte en ram apoyada en HLE
 }
static int ack(int l){ int e=pendA&mfp[7]; for(int b=7;b>=0;b--) if(e>>b&1){pendA&=~(1<<b); goto A; A:; int more=(pendA&mfp[7])|(pendB&mfp[9]); m68k_set_irq(more?6:0); return 0x48+b;}
 e=pendB&mfp[9]; for(int b=7;b>=0;b--) if(e>>b&1){pendB&=~(1<<b); int more=(pendB&mfp[9]); m68k_set_irq(more?6:0); return 0x40+b;}
 m68k_set_irq(0); return M68K_INT_ACK_SPURIOUS;}
static void upd(){ m68k_set_irq(((pendA&mfp[7])|(pendB&mfp[9]))?6:0);}
static u32 rgb(u16 c){int g=c>>11,r=c>>6&31,b=c>>1&31,i=c&1; r=r*2+i;g=g*2+i;b=b*2+i; return (r*255/63)<<16|(g*255/63)<<8|(b*255/63);}
#define VC16(o) (io_vc[o]<<8|io_vc[(o)+1])
#define SP16(o) (spr[o]<<8|spr[(o)+1])
#define CR(n) (crtc[(n)*2]<<8|crtc[(n)*2+1])
int layers=0xff, nospr=0;
unsigned short lnt[256][20]; /* por linea: scroll X/Y de texto y paleta 0 */
static void rline(int y){ lnt[y&255][0]=CR(10);lnt[y&255][1]=CR(11); lnt[y&255][18]=SP16(0x808); for(int i=0;i<16;i++)lnt[y&255][2+i]=VC16(0x200+i*2); u32*o=fb+y*256; int r0=io_vc[0x401]&3,r1=VC16(0x500),r2=VC16(0x600)&(layers|0xff00);
 u16 gs[256];u8 gt[256];memset(gt,0,256); static u8 sl[256];
 int col=r0;
 if(r2&15||(r2&16)){
  for(int x=0;x<256;x++){ int done=0;
   if(col==0){ for(int k=0;k<4&&!done;k++){int pg=r1>>(k*2)&3; if(!(r2>>k&1))continue; /* el bit activa el puesto de prioridad, no la pagina */ int X=(x+CR(12+pg*2))&511,Y=(y+CR(13+pg*2))&511; u8*p=gv+(Y*512+X)*2; int v=(p[0]<<8|p[1])>>(pg*4)&15; if(v){ if((r2&0x1800)==0x1800&&k==0){gs[x]=VC16((v&14)*2);gt[x]=1+(v&1);} else {gs[x]=VC16(v*2);gt[x]=1;} done=1; if(gt[x]==2)for(int j=1;j<4;j++){ if(!(r2>>j&1))continue; int p2=r1>>(j*2)&3; int X2=(x+CR(12+p2*2))&511,Y2=(y+CR(13+p2*2))&511; u8*q=gv+(Y2*512+X2)*2; int w=(q[0]<<8|q[1])>>(p2*4)&15; if(w){int a=gs[x],b=VC16(w*2); if(b||w){gs[x]=(((a>>11)+(b>>11))>>1)<<11|(((a>>6&31)+(b>>6&31))>>1)<<6|(((a>>1&31)+(b>>1&31))>>1)<<1; gt[x]=1;} break;} } }} }
   else if(col==1){ for(int k=0;k<4&&!done;k+=2){int pg=(r1>>(k*2)&3)>>1; if(!(r2>>k&3))continue; 
      int X=(x+CR(12+pg*4))&511,Y=(y+CR(13+pg*4))&511; u8*p=gv+(Y*512+X)*2; int v=p[1-pg]&15; X=(x+CR(14+pg*4))&511,Y=(y+CR(15+pg*4))&511; p=gv+(Y*512+X)*2; v|=p[1-pg]&0xf0; if(v){ if((r2&0x1800)==0x1800&&k==0){gs[x]=VC16((v&254)*2);gt[x]=1+(v&1); if(v&1&&(r2>>2&3)){ int p2=(r1>>4&3)>>1; int X=(x+CR(12+p2*4))&511,Y=(y+CR(13+p2*4))&511; u8*p=gv+(Y*512+X)*2; int w=p[1-p2]&15; X=(x+CR(14+p2*4))&511,Y=(y+CR(15+p2*4))&511; p=gv+(Y*512+X)*2; w|=p[1-p2]&0xf0; if(w){int a=gs[x],b=VC16(w*2); gs[x]=(((a>>11)+(b>>11))>>1)<<11|(((a>>6&31)+(b>>6&31))>>1)<<6|(((a>>1&31)+(b>>1&31))>>1)<<1; gt[x]=1;} }} else {gs[x]=VC16(v*2);gt[x]=1;} done=1;}} }
  }}
 u16 ts[256];u8 tt[256];memset(tt,0,256);
 if(r2&0x20){int Y=(y+CR(11))&1023,xo=CR(10); for(int x=0;x<256;x++){int X=(x+xo)&1023; u32 q=Y*128+X/8; int b=7-(X&7); int v=(tv[q]>>b&1)|(tv[q+0x20000]>>b&1)<<1|(tv[q+0x40000]>>b&1)<<2|(tv[q+0x60000]>>b&1)<<3; if(v){ts[x]=VC16(0x200+v*2);tt[x]=ts[x]!=0;} /* color 0000 = transparente */}}
 u16 ss[256];u8 st[256];memset(st,0,256);
 if(r2&0x40&&(spr[0x808]&2)){ u8 pr[256];u8 sc[256];memset(pr,0,256);
  for(int n=0;n<128&&!(nospr&1);n++){u8*s=spr+n*8; int p=s[7]&3; if(!p)continue; int sx=(s[0]<<8|s[1])&1023,sy=(s[2]<<8|s[3])&1023; int dy=y+16-sy; if(dy<0||dy>15)continue; int c=s[4]<<8|s[5]; if(c&0x8000)dy=15-dy;
   u8*g=spr+0x8000+(c&255)*128+dy*4; for(int i=0;i<16;i++){int x=sx-16+i; if(x<0||x>255||pr[x])continue; int q=c&0x4000?15-i:i; u8 b=g[(q>>3)*64+(q&7)/2]; int v=q&1?b&15:b>>4; if(v){pr[x]=p*2; sc[x]=(c>>8&15)<<4|v;}}}
  int bc=SP16(0x808); for(int b=0;b<2;b++){ int on=(bc>>(b*3)&1)&&!(nospr>>(b+1)&1),ts_=bc>>(b*3+1)&3; if(!on)continue; int h16=SP16(0x810)&3; int bp=b?3:5; int X0=SP16(0x800+b*4),Y=(y+SP16(0x802+b*4)); u8*m=spr+(ts_==1?0xe000:0xc000);
    for(int x=0;x<256;x++){int X=x+X0; int e,v,c; if(!h16){ u8*t=m+(((Y>>3)&63)*64+((X>>3)&63))*2; c=t[0]<<8|t[1]; int px=X&7,py=Y&7; if(c&0x4000)px^=7; if(c&0x8000)py^=7; u8 q=spr[0x8000+(c&255)*32+py*4+px/2]; v=px&1?q&15:q>>4;}
      else {u8*t=m+(((Y>>4)&63)*64+((X>>4)&63))*2; c=t[0]<<8|t[1]; int px=X&15,py=Y&15; if(c&0x4000)px^=15; if(c&0x8000)py^=15; u8 q=spr[0x8000+(c&255)*128+py*4+(px>>3)*64+(px&7)/2]; v=px&1?q&15:q>>4;}
      if(v&&pr[x]<bp){pr[x]=bp;sc[x]=(c>>8&15)<<4|v;}}}
  for(int x=0;x<256;x++)if(pr[x]&&sc[x]){ss[x]=VC16(0x200+sc[x]*2);st[x]=ss[x]!=0;}
 }
 int ps=r1>>12&3,pt=r1>>10&3,pg=r1>>8&3;
 for(int x=0;x<256;x++){ int c=0; for(int k=0;k<3;k++){ if(ps==k&&st[x]){c=ss[x];break;} if(pt==k&&tt[x]){c=ts[x];break;} if(pg==k&&gt[x]==1){c=gs[x];break;} if(pg==k&&gt[x]==2){ int b=st[x]?ss[x]:tt[x]?ts[x]:0,a=gs[x]; c=(((a>>11)+(b>>11))>>1)<<11|(((a>>6&31)+(b>>6&31))>>1)<<6|(((a>>1&31)+(b>>1&31))>>1)<<1; break; } } o[x]=rgb(c);}
}
static u32 rel32(u8*p){return p[0]<<24|p[1]<<16|p[2]<<8|p[3];}
int x68_init(const char*exe,const char*a,const char*b){ strcpy(dirA,a);strcpy(dirB,b); static u8 buf[0x100000]; FILE*f=fopen(exe,"rb"); int n=fread(buf,1,sizeof buf,f);fclose(f);
 u32 tx=rel32(buf+12),da=rel32(buf+16),bs=rel32(buf+20),rs=rel32(buf+24); memset(ram,0,RAMSZ); memcpy(ram+LOAD,buf+64,tx+da); u8*r=buf+64+tx+da,*e=r+rs; u32 q=0; while(r<e){u32 v=r[0]<<8|r[1];r+=2; if(v==1){v=rel32(r);r+=4;} q+=v; u8*p=ram+LOAD+q; u32 x=rel32(p)+LOAD; p[0]=x>>24;p[1]=x>>16;p[2]=x>>8;p[3]=x;}
 for(int i=0;i<256;i++)vec(i,HLE+0x1000);
 // stubs con rte: hook y despues rte en ram 0x1000
 static const u32 h[4]={0x500,0x510,0x520,0x530};
 vec(11,0x1000);vec(47,0x1010);vec(32,0x1020);vec(33,0x1030);vec(34,0x1030);vec(35,0x1030);vec(36,0x1040);
 #define PUT(a,...) {u16 z[]={__VA_ARGS__}; for(int i=0;i<(int)(sizeof z/2);i++){ram[(a)+i*2]=z[i]>>8;ram[(a)+i*2+1]=z[i];}}
 for(int i=0;i<256;i++){u32 t=HLE+i*2; ram[0x400+i*4]=t>>24;ram[0x401+i*4]=t>>16;ram[0x402+i*4]=t>>8;ram[0x403+i*4]=t;}
 ram[0x1000]=0; 
 // los HLE 0x500.. se ejecutan como RTS: se entra con jsr y luego rte
 vec(11,HLE+0x500);vec(47,HLE+0x510);vec(32,HLE+0x520);
 PUT(0x1030,0x4e73); PUT(0x1040,0x7000,0x4e73);
 crtc[4*2]=2;crtc[4*2+1]=0x37;crtc[0xd]=0x28;crtc[0xe]=2;crtc[0xf]=0x28;
 mfp[0x17]=0x48; ram[0]=0;vec(0,0x1f0000);vec(1,LOAD);
 m68k_init();m68k_set_cpu_type(M68K_CPU_TYPE_68000);m68k_set_int_ack_callback(ack);m68k_set_instr_hook_callback(hook);m68k_pulse_reset();
 m68k_set_reg(M68K_REG_A1,LOAD+tx+da+bs); m68k_set_reg(M68K_REG_A0,LOAD-0x100); return tx+da;}
u32 busy_;
void x68_frame(void){ int tot=CR(4)+1; if(tot<100)tot=568; int hs=CR(9);
 static int acc;
 for(line_=0;line_<tot;line_++){ 
  int l=line_; if(l==(int)CR(9))pendA|=0x40; if(l==(int)CR(7))pendA|=0x20; pendA|=0x80&mfp[7]; pendA&=mfp[7];
  if(tdrun&&--tdcount<=0){pendB|=0x10;tdcount=2;} pendB&=mfp[9];
  upd(); int y=l-(int)CR(6); 
  m68k_execute(317); if(rcopy){int s_=crtc[0x2c],d_=crtc[0x2d]; for(int p=0;p<4;p++) if(crtc[0x2b]>>p&1) memmove(tv+p*0x20000+d_*512,tv+p*0x20000+s_*512,512);}
  if(y>=0&&y<512&&(y&1)) rline(y>>1);
 } frame_++; }
