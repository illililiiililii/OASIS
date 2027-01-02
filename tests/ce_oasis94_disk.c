/* ARM model of the R16.1 DiskA3 preference operations. No host disk. */
#include <stdint.h>
typedef uint32_t U;
typedef uint16_t W;
typedef void *H;
enum {MEDIA63=16};
static struct {int8_t lab94;}settings55;
static U len[7],error,writes,opens,closes,fault,guards;
static U content[7][2];
static int owns55(void){return fault!=1;}
static int save_guard62(void){return fault!=2 && !(fault==3 && ++guards==3);}
static H CreateFileW(const W*,U,U,U,U,U,U);
static U GetLastError(void){return error;}
static int CloseHandle(H file){closes++;return fault!=4;}
static int ReadFile(H file,U *words,U size,U *n,U unused){
    U i=(U)file-1;
    words[0]=content[i][0];
    words[1]=content[i][1];
    *n=len[i];
    return fault!=5 && *n<=size;
}
static int WriteFile(H file,const U *words,U size,U *n,U unused){
    if(file!=(H)1 || size!=8 || fault==6)return 0;
    writes++;
    content[0][0]=words[0];
    content[0][1]=words[1];
    *n=len[0]=fault==7 ? 4 : size;
    return 1;
}
static int FlushFileBuffers(H file){return fault!=8;}
static int DeleteFileW(const W*);
#define OASIS_PERSIST94
#include "../src/ce/experiments/lab94.h"
static U index94(const W *path){
    for(U i=0;i<7;i++)if(path && paths94[i]==path)return i;
    return 7;
}
static H CreateFileW(const W *path,U mode,U share,U z,U open,U attr,U u){
    U i=index94(path);
    error=5;
    if(i>=7 || z || u || attr!=0x80 || fault==9)return (H)-1;
    if(open==1 && !i && !share && mode==0x40000000u){
        if(len[i] || fault==10)return (H)-1;
        len[i]=1;
    }else if(open==3 && mode==0x80000000u && share==1){
        if(!len[i]){error=2;return (H)-1;}
    }else return (H)-1;
    opens++;
    return (H)(i+1);
}
int MoveFileW(const W *from,const W *to){
    U a=index94(from),b=index94(to);
    if(a>6 || b>6 || len[a]!=8 || len[b] || fault==11)return 0;
    content[b][0]=content[a][0];
    content[b][1]=content[a][1];
    len[b]=len[a];len[a]=0;
    return 1;
}
static int DeleteFileW(const W *path){
    U i=index94(path);
    if(i>6 || !len[i] || fault==12)return 0;
    len[i]=0;
    return 1;
}
int exercise(void){
    if(read94()!=0 || !save94(0) || !save94(0) || !save94(2) || read94()!=6)return 1;
    settings55.lab94=read94();
    if(settings55.lab94!=6 || !save94(0) || read94()!=4 || !save94(2) || read94())return 2;
    if(writes!=1 || opens!=closes)return 3;
    for(fault=1;fault<=11;fault++){
        guards=len[0]=0;
        settings55.lab94=0;
        if(save94(0) || len[1] || opens!=closes)return 10+fault;
    }
    fault=len[0]=0;
    if(!save94(2) || read94()!=4)return 22;
    fault=12;
    if(save94(2) || read94()!=4)return 23;
    fault=0;
    len[1]=1;
    if(read94()!=-1 || save94(2) || len[1]!=1 || len[4]!=8)return 24;
    len[1]=8;
    if(read94()!=-1)return 25;
    content[1][0]=tag94[0];content[1][1]=tag94[1];
    if(read94()!=-1 || save94(2))return 26;
    len[1]=0;
    settings55.lab94=1;
    if(save94(0) || read94()!=4 || opens!=closes)return 27;
    return 0;
}
