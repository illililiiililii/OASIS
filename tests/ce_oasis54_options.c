/* Simulated CE file contracts, no physical or host filesystem. */
#include "../src/ce/ce_minimal.h"
#define W54_(s) L##s
#define W54(s) W54_(s)
uint32_t GetFileAttributesW(const CE_WCHAR *);
#include "../src/ce/experiments/home54_options.h"

static unsigned present, blocked, mode, writes, closed, opened, error;

static int marker(const CE_WCHAR *p)
{
    for(unsigned i=0;i<3;i++) if(p==option_paths54[i])return i;
    return -1;
}
uint32_t GetLastError(void){return error;}
uint32_t GetFileAttributesW(const CE_WCHAR *p)
{
    int i=marker(p);
    error=2;
    if(i<0) return blocked ? 0x80U : UINT32_MAX;
    if(mode==1){error=5;return UINT32_MAX;}
    if(mode==2)return 0x10;
    return present&(1u<<i) ? 0x80U : UINT32_MAX;
}
CE_HANDLE CreateFileW(const CE_WCHAR *p,uint32_t access,uint32_t share,void *sa,
                     uint32_t how,uint32_t attr,CE_HANDLE h)
{
    int i=marker(p);
    if(i<0 || mode==3)return (CE_HANDLE)-1;
    if(how==1 && !(present&(1u<<i)) && access==0x40000000U){
        ++writes;
        present|=1u<<i;
    } else if(how!=3 || access!=0x80000000U || !(present&(1u<<i)))return (CE_HANDLE)-1;
    ++opened;
    return (CE_HANDLE)1;
}
int ReadFile(CE_HANDLE f,void *b,uint32_t n,uint32_t *r,void *o)
{ *r=mode==4;return mode!=5; }
int CloseHandle(CE_HANDLE h){++closed;return mode!=6;}
int FlushFileBuffers(CE_HANDLE h){return mode!=7;}
int DeleteFileW(const CE_WCHAR *p)
{
    if(mode==8 || marker(p)<0)return 0;
    ++writes;present&=~(1u<<marker(p));return 1;
}
int exercise(void)
{
    for(unsigned i=0;i<3;i++){
        for(unsigned j=0;j<30;j++){
            if(!toggle_option54(i,0) || present!=(1u<<i) || read_option54(i)!=1)return 1;
            if(toggle_option54(i,0) || !toggle_option54(i,1) || present)return 2;
        }
        blocked=1;
        if(toggle_option54(i,0))return 3;
        blocked=0;
        for(mode=1;mode<=8;mode++){
            present=(mode==7 || mode==3) ? 0 : (1u<<i);
            if(toggle_option54(i,!!present) || (mode==7 && present))return 4;
        }
        present=mode=0;
    }
    return writes==186 && closed==opened && !toggle_option54(3,1) ? 0 : 5;
}
