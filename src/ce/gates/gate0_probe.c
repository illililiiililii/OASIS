#include "inventory.h"
#include <bearssl_hash.h>

typedef struct {U a[10];W name[260];} Find;
typedef struct {U size,use,id,heap,module,threads,parent,priority,flags;W exe[260];U base,key;} Proc;
typedef struct {uint16_t year,month,weekday,day,hour,minute,second,ms;} Time;
typedef struct {U size,major,minor,build,platform;W text[128];} OS;
extern H FindFirstFileW(const W*,Find*);
extern int FindNextFileW(H,Find*);
extern int FindClose(H);
extern int GetVersionExW(OS*);
extern void GetSystemInfo(U*);
extern void GetSystemTime(Time*);
extern void GetLocalTime(Time*);
extern U GetTimeZoneInformation(void*);
extern int GetDiskFreeSpaceExW(const W*,Q*,Q*,Q*);
extern int GetSystemMetrics(int);
extern H LoadLibraryW(const W*);
extern int FreeLibrary(H);
extern void *GetProcAddressW(H,const W*);
extern H GetDesktopWindow(void);
extern H GetWindow(H,U);
extern U GetWindowThreadProcessId(H,U*);
extern int GetClassNameW(H,W*,int);
static U incomplete;
static void setting(const W *path,const W *const *names){
    H h;
    str("REG ");wide(path,120);
    if(!RegOpenKeyExW(HKLM,path,0,0,&h)){
        for(;*names;names++)value(h,*names);
        RegCloseKey(h);
    }else str(" unavailable");
    end();
}

#ifdef GATE47
extern int GetStoreInformation(U*);
extern int GetSystemMemoryDivision(U*,U*,U*);
extern U CeGetThreadQuantum(H);
extern int QueryPerformanceFrequency(Q*);
extern int QueryPerformanceCounter(Q*);

static void environment47(void){
    U store[2]={0},a=0,b=0,page=0;
    if(GetStoreInformation(store)){
        str("RAMFS");key("bytes",store[0]);key("free",store[1]);end();
    }else str("RAMFS unknown\r\n");
    if(GetSystemMemoryDivision(&a,&b,&page)){
        str("DIV");key("store",a);key("ram",b);key("page",page);end();
    }
    static const W *const hive[]={L"SystemHive",L"ProfileDir",L"Flags",L"RegistryFlags",0};
    static const W *const fat[]={L"DefaultFileSystem",L"Dll",L"Flags",L"FriendlyName",0};
    setting(L"Init\\BootVars",hive);
    setting(L"System\\StorageManager\\FATFS",fat);
    setting(L"System\\StorageManager\\Profiles\\SDMemory",fat);
    str("TIMER");
    U quantum=CeGetThreadQuantum((H)65);
    if(quantum!=~0U)key("probe_quantum_ms",quantum);
    Q f=0,last=0,step=~(Q)0;
    if(QueryPerformanceFrequency(&f) && f && QueryPerformanceCounter(&last)){
        key("qpc_hz",f);
        for(U i=0;i<128;i++){
            Q t;
            if(!QueryPerformanceCounter(&t)||t<last){str(" unstable");break;}
            if(t>last && t-last<step)step=t-last;
            last=t;
        }
        if(step!=~(Q)0)key("min_observed_ticks",step);
    }
    end();
    str("LAYOUT fat_type=unknown cluster_bytes=unknown rb_extents=unknown\r\n");
}

static int credential47(const W *name,U n){
    static const W *const suffix[]={L".pem",L".der",L".key",L".crt",L".cer",L".p12",L".pfx",
        L".p7b",L".p8",L".jks",L".pkcs12",L"i30-aare-peer-sha256.txt",0};
    for(U i=0;suffix[i];i++){
        U k=0;
        while(suffix[i][k])k++;
        if(n>=k && eq(name+n-k,suffix[i],k+1))return 1;
    }
    return 0;
}
#endif

static void times(void){
    Time utc={0},local={0};U zone[64]={0};
    U t=GetTickCount();
    GetSystemTime(&utc);GetLocalTime(&local);
    str("CLOCK");key("tick",t);key("year",utc.year);key("month",utc.month);key("day",utc.day);
    key("hour",utc.hour);key("minute",utc.minute);key("second",utc.second);key("ms",utc.ms);
    key("local_year",local.year);key("local_month",local.month);key("local_day",local.day);
    key("local_hour",local.hour);key("local_minute",local.minute);
    U tz=GetTimeZoneInformation(zone);key("tz_id",tz);
    if(tz!=~0U){str(" bias_minutes=");if((int)zone[0]<0){str("-");num(0U-zone[0]);}else num(zone[0]);}
    str(utc.year<2020?" utc=implausible":" utc=unverified");
    str(" rtc_source=unknown sync=unknown");end();
}
static void machine(void){
    U sys[16]={0};OS os={sizeof(os)};
    if(GetVersionExW(&os)){str("OS");key("major",os.major);key("minor",os.minor);key("build",os.build);end();}
    else incomplete=1;
    GetSystemInfo(sys);
    str("CPU");key("arch",sys[0]&65535);key("page",sys[1]);key("count",sys[5]);key("type",sys[6]);
    key("level",sys[8]&65535);key("revision",sys[8]>>16);
    key("neon_os",!!IsProcessorFeaturePresent(I30_PF_ARM_NEON));end();
    Memory m=memory();str("MEM");key("physical",m.ram);key("available",m.free);key("load",m.load);end();
    str("SCREEN");key("width",GetSystemMetrics(0));key("height",GetSystemMetrics(1));
    str(" ddraw_live_caps=unqueried");end();
    static const W *const cpu[]={L"ProcessorNameString",L"Identifier",L"VendorIdentifier",L"~MHz",
        L"ClockSpeed",L"CPUName",L"Speed",L"HardwareVersion",L"PlatformName",L"CPUType",0};
    static const W *const disp[]={L"Dll",L"DisplayDll",L"VideoMemory",L"VideoMemorySize",L"VRAMSize",
        L"MemSize",L"Bpp",L"PixelFormat",L"BitsPerPixel",L"OverlayFormat",L"FourCC",0};
    setting(L"Hardware\\Description\\System\\CentralProcessor\\0",cpu);
    setting(L"System\\Platform",cpu);setting(L"Ident",cpu);
    setting(L"Drivers\\Display\\GPE",disp);
    setting(L"Drivers\\Display\\DirectDraw",disp);
    setting(L"System\\GDI\\Drivers",disp);
    setting(L"Drivers\\BuiltIn\\DSS",disp);
    H init;
    if(!RegOpenKeyExW(HKLM,L"Init",0,0,&init)){
        str("HKLM_Init");
        for(U i=0;i<=255;i++){
            W name[12]=L"Launch";U j=6;
            if(i>=100)name[j++]='0'+i/100;
            if(i>=10)name[j++]='0'+(i/10)%10;
            name[j]='0'+i%10;
            value(init,name);
        }
        end();RegCloseKey(init);
    }else incomplete=1;
}
static void processes(void){
    /* Stock .061 XIP module. No search for DLLs on the USB volume. */
    H lib=LoadLibraryW(L"\\Windows\\toolhelp.dll");
    U count=0,explorer=0;
    if(lib){
        H (*snapshot)(U,U)=GetProcAddressW(lib,L"CreateToolhelp32Snapshot");
        int (*close_snap)(H)=GetProcAddressW(lib,L"CloseToolhelp32Snapshot");
        int (*first)(H,Proc*)=GetProcAddressW(lib,L"Process32First");
        int (*next)(H,Proc*)=GetProcAddressW(lib,L"Process32Next");
        if(snapshot && close_snap && first && next){
            H ss=snapshot(2,0);
            if(ss && ss!=BAD){
                Proc p={sizeof(p)};
                for(int ok=first(ss,&p);ok && count<256;ok=next(ss,&p)){
                    count++;
                    str("PROCESS ");wide(p.exe,260);key("pid",p.id);key("ppid",p.parent);key("threads",p.threads);end();
                    if(eq(p.exe,L"explorer.exe",260) || eq(p.exe,L"\\Windows\\explorer.exe",260))explorer=1;
                }
                if(!close_snap(ss))incomplete=1;
            }
        }
        FreeLibrary(lib);
    }
    if(!count || count==256)incomplete=1;
    str("SNAPSHOT");key("count",count);key("explorer_seen",explorer);end();
    H win=GetWindow(GetDesktopWindow(),5);
    for(U i=0;win && i<80;i++,win=GetWindow(win,2)){
        W name[96]={0};U pid=0;
        GetWindowThreadProcessId(win,&pid);
        if(GetClassNameW(win,name,96)){str("WINDOW ");wide(name,96);key("pid",pid);end();}
    }
}
static void storage(void){
    Store s={sizeof(s)};H it=FindFirstStore(&s);
    if(it && it!=BAD){
        for(U n=0;n<16;n++){
            str("STORE ");wide(s.dev,8);str(" ");wide(s.profile,32);key("type",s.type);
            key("sector_bytes",s.sector_bytes);key("sectors",s.sectors);
            key("partitions",s.parts);key("mounts",s.mounts);end();
            s=(Store){sizeof(s)};
            if(!FindNextStore(it,&s))break;
        }
        if(!FindCloseStore(it))incomplete=1;
    }else incomplete=1;
    const W *paths[]={L"\\DiskA\\",L"\\DiskA2\\",L"\\DiskA3\\",L"\\DiskB\\"};
    for(U i=0;i<4;i++){
        Volume v={sizeof(v)};Q available,total,free;
        str("VOLUME ");wide(paths[i],40);
        if(CeGetVolumeInfoW(paths[i],0,&v)){
            str(" ");wide(v.store,32);str(" ");wide(v.part,32);
            key("block",v.block);key("flags",v.flags);key("attr",v.attr);
        }else incomplete=1;
        if(GetDiskFreeSpaceExW(paths[i],&available,&total,&free)){
            key("available",available);key("total",total);key("free",free);
        }else{str(" unavailable");incomplete=1;}
        end();
    }
}

static W path[260]=L"\\DiskA\\Application";
static uint8_t block[32768];
static U files,visited,began;
static Q bytes;
static int hash_file(U size){
    H f=CreateFileW(path,0x80000000U,1,0,3,0x80,0);
    if(!f || f==BAD)return 0;
    U hi=0;
    int ok=GetFileSize(f,&hi)==size && !hi;
    br_sha256_context ctx; br_sha256_init(&ctx);
    for(U off=0;ok && off<size;){
        uint32_t read=0;
        U n=size-off<sizeof(block)?size-off:sizeof(block);
        if(GetTickCount()-began>600000 || !ReadFile(f,block,n,&read,0) || n!=read){ok=0;break;}
        br_sha256_update(&ctx,block,n);off+=n;
    }
    if(GetFileSize(f,&hi)!=size || hi)ok=0;
    if(!CloseHandle(f))ok=0;
    if(!ok)return 0;
    uint8_t hash[32];br_sha256_out(&ctx,hash);
    str("APP ");wide(path,260);key("size",size);str(" sha256=");
    for(U i=0;i<32;i+=4)hex32(((U)hash[i]<<24)|(hash[i+1]<<16)|(hash[i+2]<<8)|hash[i+3]);
    end();files++;bytes+=size;
    return 1;
}
static void walk(U len,U depth){
    if(depth>10 || len>=257){incomplete=1;return;}
    Find data={0};
    path[len]='\\';path[len+1]='*';path[len+2]=0;
    H dir=FindFirstFileW(path,&data);
    if(dir==BAD || !dir){incomplete=1;return;}
    for(;;){
        W *name=data.name;
        if(++visited>2048 || GetTickCount()-began>600000){incomplete=1;break;}
        if(!eq(name,L".",260) && !eq(name,L"..",260)){
            U j=0;
            while(j<260 && name[j] && name[j]!='/' && name[j]!='\\' && name[j]!=':')j++;
            if(!j || j>=260 || name[j] || len+j+1>=260 || (data.a[0]&0x440)){
                incomplete=1;
            }else{
                memcpy(path+len+1,name,(j+1)*2);
                if(data.a[0]&16)walk(len+j+1,depth+1);
#ifdef GATE47
                else if(credential47(name,j)){
                    str("CREDENTIAL_NAME ");wide(path,260);end();
                }
#endif
                else if(data.a[7] || bytes+data.a[8]>(512ULL<<20) || !hash_file(data.a[8])){
                    str("UNREAD ");wide(path,260);end();incomplete=1;
                }
            }
        }
        if(!FindNextFileW(dir,&data)){
            if(GetLastError()!=18)incomplete=1;
            break;
        }
    }
    if(!FindClose(dir))incomplete=1;
}

int inspect_gate(void){
    began=GetTickCount();times();machine();
#ifdef GATE47
    environment47();
#endif
    sync_log("BEFORE_PROCESS_SNAPSHOT");processes();
    drivers();storage();
    sync_log("BEFORE_APP_SCAN");
    walk(sizeof(L"\\DiskA\\Application")/2-1,0);
#ifdef GATE47
    /* The original .061 APP archive also installs seven shared DLLs and
     * Model.bin. Do not recurse through unrelated storage roots. */
    memcpy(path,L"\\DiskA\\Shared",sizeof(L"\\DiskA\\Shared"));
    walk(sizeof(L"\\DiskA\\Shared")/2-1,0);
    memcpy(path,L"\\DiskA\\model.bin",sizeof(L"\\DiskA\\model.bin"));
    Find model={0};
    H found=FindFirstFileW(path,&model);
    if(!found || found==BAD)incomplete=1;
    else if(!FindClose(found) || (model.a[0]&0x450) || model.a[7] ||
            !eq(model.name,L"model.bin",260) || bytes+model.a[8]>(512ULL<<20) ||
            !hash_file(model.a[8]))incomplete=1;
#endif
    str("APP_SUMMARY");key("files",files);key("bytes",bytes);end();
    if(GetTickCount()-began<1200)Sleep(1200);
    times();
    return incomplete || !files;
}
