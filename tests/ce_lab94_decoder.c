/* Independent PC model. Invoke the receiver selector with real .OPT format. */
#define I30_RUNTIME_ACCELERATION 1
#define I30_CE_DSP_VIDEO 1
#define I30_VID1_STREAM23 1
#include "../src/ce/experiments/ce_projection94.c"

static U mask,err,damage,reads;
static uint8_t permission;
U GetFileAttributesW(const W *path){return 0xffffffffu;}
U GetLastError(void){return err;}
H CreateFileW(const W *path,U access,U share,H d,U mode,U flags,H t){
    err=5;
    if(access!=0x80000000u || share!=1 || d || mode!=3 || flags!=0x80 || t)return (H)-1;
    if(path[8]=='i')return (H)8;
    for(int i=0;i<7;i++)if(path==paths94[i]){
        if(mask&(1<<i))return (H)(i+1);
        err=2;
    }
    return (H)-1;
}
int CloseHandle(H h){return h && h!=(H)-1;}
int ReadFile(H h,void *data,U bytes,U *count,void *overlapped){
    if(h==(H)8 && bytes==2){
        ((uint8_t *)data)[0]=permission;
        *count=1;
        return 1;
    }
    ++reads;
    if(bytes<8 || overlapped)return 0;
    U *out=data;
    out[0]=0x3439414f;
    out[1]=0x0142414c^damage;
    *count=8;
    return 1;
}
int exercise(void){
    for(int n=0;n<7;++n){
        if(n==3)continue;
        mask=n?(1u<<n):0;
        reads=0;
        permission=I30_ACCEL_SOFTWARE;
        if(preferred94()!=I30_ACCEL_SOFTWARE || reads)return 1;
        permission=I30_ACCEL_DSP;
        if(preferred94()!=((n&3)==1?I30_ACCEL_SOFTWARE:I30_ACCEL_DSP))return 2;
    }
    mask=4;
    damage=1;
    if(preferred94()!=I30_ACCEL_SOFTWARE)return 3;
    damage=0;
    mask=6;
    if(preferred94()!=I30_ACCEL_SOFTWARE)return 4;
    mask=1;
    return preferred94()!=I30_ACCEL_SOFTWARE;
}
