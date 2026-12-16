/* OASIS offline .061 DiskA geometry only. Immutable snapshot required.
   No physical driver, write API or mount. A clean result is not install approval. */
typedef unsigned int U27;
typedef unsigned char B27;
typedef struct {
    int (*read)(U27 relative_sector, B27 *destination);
    U27 owned, allocated, outside, largest, lba;
    B27 used[64001], fat[512], other[512], dirs[16][512];
} Scan27;

static U27 le27(const B27 *p) {
    return p[0]|((U27)p[1]<<8)|((U27)p[2]<<16)|((U27)p[3]<<24);
}

enum { IO27=1, BPB27, SPLIT27, LINK27, SIZE27, DEPTH27, LOST27, WINDOW27, FLAGS29, BACKUP29, INFO29 };

static int walk27(Scan27 *s,U27 c,U27 depth,int dir,U27 need) {
    U27 count=0;
    int scanning=dir;
    if(depth>=16) return DEPTH27;
    for(;;) {
        if(c<2 || c>=512002) return LINK27;
        U27 mask=1u<<(c&7);
        if(s->used[c>>3]&mask) return LINK27;
        s->used[c>>3]|=mask;
        count++;
        s->owned++;
        if(scanning) {
            B27 *d=s->dirs[depth];
            if(s->read(12288+c-2,d)!=512) return IO27;
            for(U27 i=0;i<16;i++,d+=32) {
                if(!d[0]) { scanning=0; break; }
                if(d[0]==0xe5 || (d[11]&8)) continue;
                if(d[0]=='.' && (d[1]==' ' || d[1]=='.')) {
                    U27 j=2;
                    while(j<11 && d[j]==' ') j++;
                    if(j==11) continue;
                }
                U27 h=(le27(d+20)<<16)|(le27(d+26)&65535);
                U27 n=le27(d+28);
                if(!h && !n && !(d[11]&16)) continue;
                int status=walk27(s,h,depth+1,d[11]&16,(n>>9)+!!(n&511));
                if(status) return status;
            }
        }
        U27 lba=3072+(c>>7);
        if(lba!=s->lba) {
            if(s->read(lba,s->fat)!=512) return IO27;
            s->lba=lba;
        }
        c=le27(s->fat+4*(c&127))&0xfffffff;
        if(c>=0xffffff8) break;
    }
    return !dir && need!=count ? SIZE27 : 0;
}

static int scan27(Scan27 *s) {
    if(!s || !s->read) return IO27;
    s->owned=s->allocated=s->outside=s->largest=s->lba=0;
    for(U27 i=0;i<sizeof s->used;i++) s->used[i]=0;
    B27 *p=s->fat;
    if(s->read(0,p)!=512) return IO27;
    U27 root=le27(p+44);
    if(p[510]!=85 || p[511]!=170 || p[11] || p[12]!=2 || p[13]!=1 ||
       p[14] || p[15]!=12 || p[16]!=2 || le27(p+17) || p[22] || p[23] ||
       le27(p+32)!=524288 || le27(p+36)!=4608 || le27(p+40) ||
       root!=2 || p[21]!=0xf8 || le27(p+48)!=0x00060001u) return BPB27;
    /* Use only the pinned .061 layout. Never elect or repair a mirror. */
    if(s->read(6,s->other)!=512) return IO27;
    for(U27 i=0;i<512;i++) if(p[i]!=s->other[i]) return BACKUP29;
    for(U27 l=1;l<=7;l+=6) {
        if(s->read(l,p)!=512) return IO27;
        U27 free_hint=le27(p+488), next_hint=le27(p+492);
        if(le27(p)!=0x41615252 || le27(p+484)!=0x61417272 ||
           le27(p+508)!=0xaa550000u ||
           (free_hint!=0xffffffffu && free_hint>512000) ||
           (next_hint!=0xffffffffu && (next_hint<2 || next_hint>=512002)))
            return INFO29;
    }
    U27 run=0;
    for(U27 k=0;k<4608;k++) {
        if(s->read(3072+k,p)!=512 || s->read(7680+k,s->other)!=512) return IO27;
        for(U27 j=0;j<128;j++) {
            U27 c=k*128+j,v=le27(p+4*j);
            if(v!=le27(s->other+4*j)) return SPLIT27;
            if(c<2 && (v&0xfffffff)!=(c ? 0xfffffff : 0xffffff8)) return FLAGS29;
            if(c<2 || c>=512002) continue;
            if(v&0xfffffff) {
                s->allocated++;
                if(c>=393216) s->outside++;
                run=0;
            } else if(c<393216 && ++run>s->largest) s->largest=run;
        }
    }
    int error=walk27(s,root,0,1,0);
    if(error) return error;
    if(s->allocated!=s->owned) return LOST27;
    return s->outside ? WINDOW27 : 0;
}
