#include "gate.h"
static H output;
static U pos,used;
static char buffer[8192],check[8192];
static const char digits[]="0123456789abcdef";
static const char ticket[]="OASIS43 " TOOL " NEW\r\n";
static U lower(U c){return c>='A' && c<='Z'? c+32:c;}
int eq(const W *a,const W *b,U limit) {
    for(U i=0;i<limit;i++){
        if(lower(a[i])!=lower(b[i])) return 0;
        if(!a[i]) return 1;
    }
    return 0;
}

static int usb(void) {
    W path[260]={0};
    U n=GetModuleFileNameW(0,path,260);
    if(!n || n>=260 || !eq(path,ROOT WSTR(TOOL) WSTR(".exe"),260)) return 0;
    Volume v={sizeof(v)},internal={sizeof(internal)};
    if(!CeGetVolumeInfoW(path,0,&v) || !CeGetVolumeInfoW(WSTR("\\DiskA\\"),0,&internal) ||
       !v.store[0] || !internal.store[0] || eq(v.store,internal.store,32) ||
       (v.attr & (1|8|16)) || (v.flags & (16|64)) || !(v.flags&32)) return 0;
    Store s={sizeof(s)};
    H it=FindFirstStore(&s);
    if(!it || it==BAD) return 0;
    U matches=0;
    for(U i=0;;i++){
        if(i>=16){matches=0;break;}
        if(eq(v.store,s.dev,8) || eq(v.store,s.name,32)){
            /* STORAGE_DEVICE_TYPE_USB, not simply a removable volume. */
            if(!((s.type|s.sdi_type)&1024) || eq(s.dev,WSTR("DSK1:"),8) ||
               eq(internal.store,s.dev,8) || eq(internal.store,s.name,32)){
                matches=0;break;
            }
            ++matches;
        }
        s=(Store){sizeof(s)};
        if(!FindNextStore(it,&s)) break;
    }
    return FindCloseStore(it) && matches==1;
}

static void stop(U code) {
    if(output && output!=BAD && !CloseHandle(output)) code=92;
    ExitThread(code);
}
static void flush(void) {
    uint32_t n=0;
    if(!used) return;
    if(pos+used>1048576 || SetFilePointer(output,pos,0,0)!=pos ||
       !WriteFile(output,buffer,used,&n,0) || n!=used || !FlushFileBuffers(output) ||
       SetFilePointer(output,pos,0,0)!=pos || !ReadFile(output,check,used,&n,0) ||
       n!=used || memcmp(check,buffer,used)) stop(91);
    pos+=used; used=0;
}
static void put(char c){if(used==sizeof(buffer))flush();buffer[used++]=c;}
void str(const char *s){while(*s)put(*s++);}
void wide(const W *s,U max){
    while(max-- && *s){
        U c=*s++;
        if(c>32 && c<127 && c!='%')put(c);
        else {put('%');for(int i=12;i>=0;i-=4)put(digits[(c>>i)&15]);}
    }
}
void num(Q v){
    char t[20];uint32_t n=0;
    do{t[n++]='0'+v%10;v/=10;}while(v);
    while(n)put(t[--n]);
}
void key(const char *k,Q v){put(' ');str(k);put('=');num(v);}
void hex32(U v){for(int i=28;i>=0;i-=4)put(digits[(v>>i)&15]);}
void end(void){str("\r\n");}
void sync_log(const char *label){str(label);key("tick",GetTickCount());end();flush();}
void fail(const char *reason){str("FAIL ");sync_log(reason);stop(20);__builtin_unreachable();}

void i30_ce_entry(void){
    if(!usb())ExitThread(80);
    output=CreateFileW(ROOT WSTR(TOOL) WSTR(".log"),0xc0000000U,0,0,3,0x80,0);
    if(output==BAD || !output)ExitThread(81);
    U high=0;uint32_t got=0;
    pos=sizeof(ticket)-1;
    if(GetFileSize(output,&high)!=pos || high ||
       !ReadFile(output,check,pos,&got,0) || got!=pos || memcmp(ticket,check,pos)) stop(82);
    sync_log("BEGIN " TOOL);
#ifdef GATE47
    U attr=GetFileAttributesW(WSTR("\\DiskA\\install.a"));
    if(attr!=~0U)fail("install.a_present");
    if(GetLastError()!=2)fail("install.a_unknown");
    sync_log("install.a_absent");
#endif
    int code=inspect_gate();
    sync_log(code?"END PARTIAL":"END OK");
    stop(code);
}
