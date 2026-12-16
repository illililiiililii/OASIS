/* OASIS offline .061 command-boundary diagnostics. Never used for admission.
   Caller supplies a 256 MiB copy and a 512002-word zeroed epoch array.
   Unaligned loads are avoided. No writes to volume or OS calls. */
typedef unsigned int U;
typedef unsigned char B;
static U rd(const B *v) {
    return (U)v[0] | ((U)v[1]<<8) | ((U)v[2]<<16) | ((U)v[3]<<24);
}
typedef struct {
    const B *v;
    U *seen;
    U epoch, total, mismatch, first_bad;
} Walk;
static int visit(Walk *w, U c, U expected, int dir, U depth) {
    U count=0, head=c;
    int scan=dir;
    if(depth>64) return -1;
    for(;;) {
        if(c<2 || c>=512002 || w->seen[c]==w->epoch) return -2;
        w->seen[c]=w->epoch;
        w->total++;
        count++;
        if(scan) {
            const B *d=w->v+512u*(12288+c-2);
            for(U i=0;i<16;i++,d+=32) {
                if(!d[0]) {scan=0; break;}
                if(d[0]==0xe5 || (d[11]&8)) continue;
                if(d[0]=='.' && (d[1]==' ' || d[1]=='.')) {
                    U j=2;
                    while(j<11 && d[j]==' ') j++;
                    if(j==11) continue;
                }
                U first=(rd(d+20)<<16)|(rd(d+26)&65535u), len=rd(d+28);
                if(!first && !len && !(d[11]&16)) continue;
                int rc=visit(w,first,(len>>9)+!!(len&511),d[11]&16,depth+1);
                if(rc) return rc;
            }
        }
        c=rd(w->v+3072u*512u+4*c)&0xfffffff;
        if(c>=0xffffff8) break;
    }
    if(!dir && count!=expected) {
        if(!w->mismatch) w->first_bad=head;
        w->mismatch++;
    }
    return 0;
}
__declspec(dllexport) int observe(const B *v, U len, U *seen, U words, U epoch, U *out) {
    if(len!=268435456u || words!=512002 || !epoch) return -3;
    Walk w={v,seen,epoch,0,0,0};
    int rc=visit(&w,rd(v+44),0,1,0);
    out[0]=w.total; out[1]=w.mismatch; out[2]=w.first_bad;
    return rc;
}
int _DllMainCRTStartup(void *self, U reason, void *reserved) { return 1; }
