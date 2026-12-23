/* Run actual GDdNavi startup preference handlers. Only WinCE APIs are fakes. */
#define OASIS_HOME54
#define OASIS_HOME55
#define OASIS_HOME56
#define OASIS_HOME58
#define OASIS_HOME59
#define OASIS_HOME60
#define OASIS_HOME61
#define OASIS_NATIVE55
#define I30_NATIVE_CLOCK
#include "../src/ce/gd13my_home.c"

HomeState home_state;
Settings55 settings55;
enum { NORMAL, NO_KEY, STALE, BUSY, UPDATE, SAFE, ACCESS, INVALID, WRONG_TYPE,
       WRONG_SIZE, CREATE_ERROR, STALE_ON_OPEN, UPDATE_ON_OPEN, WORK_ON_OPEN,
       WRITE_ERROR, READBACK_MISSING, READBACK_CHANGED, CLOSE_ERROR, WRONG_OWNER };
static unsigned scenario, value, writes, opens, closes, last_error, created;
static int equal(const W *a, const W *b)
{
    while (*a && *a==*b) { ++a; ++b; }
    return *a==*b;
}
U GetFileAttributesW(const W *path)
{
    last_error=scenario==ACCESS ? 5 : 2;
    if ((scenario==UPDATE || (scenario==UPDATE_ON_OPEN && created)) &&
        equal(path,L"\\DiskA\\install.a")) return 0;
    if (scenario==SAFE && equal(path,W54(I30_SAFE_MODE_PREF))) return 0;
    return UINT32_MAX;
}
U GetLastError(void){return last_error;}
int32_t RegOpenKeyExW(H root,const W *key,U opt,U access,H *out)
{
    if (scenario==NO_KEY && !created) return 2;
    *out=(H)1;
    ++opens;
    return 0;
}
int32_t RegCreateKeyExW(H root,const W *key,U r,W *cls,U opt,U access,
                        void *sec,H *out,U *disposition)
{
    if (scenario==CREATE_ERROR) return 5;
    *out=(H)2;
    ++opens;
    ++created;
    if (scenario==STALE_ON_OPEN) value=!value;
    if (scenario==WORK_ON_OPEN) settings55.thread=(H)1;
    return 0;
}
int32_t RegQueryValueExW(H key,const W *name,U *reserved,U *type,void *data,U *size)
{
    if (name!=startup_value || *size!=4) return 5;
    if ((scenario==NO_KEY && !writes) || (scenario==READBACK_MISSING && writes)) return 2;
    *size=scenario==WRONG_SIZE ? 2 : 4;
    *type=scenario==WRONG_TYPE ? 1 : REG_DWORD;
    *(U *)data=(scenario==READBACK_CHANGED && writes) ? !value : value;
    return 0;
}
int32_t RegSetValueExW(H key,const W *name,U r,U type,const void *data,U size)
{
    ++writes;
    if (key!=(H)2 || name!=startup_value || size!=4 || type!=REG_DWORD ||
        scenario==WRITE_ERROR) return 5;
    value=*(const U *)data;
    return 0;
}
int32_t RegCloseKey(H key){++closes; return key==(H)2 && scenario==CLOSE_ERROR ? 5 : 0;}
int InvalidateRect(H w,const CeRect *rect,int erase){return 1;}
unsigned stock_home_active_shot(void){return scenario==WRONG_OWNER ? 0 : CLOCK_SETTINGS_SHOT;}
H GetForegroundWindow(void){return home_state.clock_owner;}
int stock_home_tpeg_visible(void){return 0;}
H FindWindowW(const W *cls,const W *caption){return 0;}
H CreateEventW(void *a,int b,int c,const W *name){
    last_error=183;
    return equal(name,I30_STOCK_DISPLAY_SAFE) ? (H)3 : (H)4;
}
U WaitForSingleObject(H h,U timeout){return h==(H)3 ? 0 : 258;}
int CloseHandle(H h){return 1;}

int exercise(void)
{
    for (scenario=0;scenario<=WRONG_OWNER;scenario++) {
        unsigned shown=scenario==READBACK_MISSING ? 0 : 1;
        value=scenario==INVALID ? 2 : scenario==STALE ? 0 : shown;
        writes=opens=closes=created=0;
        home_state.prefer_home=shown;
        home_state.clock_owner=(H)9;
        home_state.setting_error=0;
        settings55.thread=scenario==BUSY ? (H)1 : 0;
#ifdef NATIVE_SETTINGS
        native_change55(2);
#else
        if (scenario==WRONG_OWNER) continue;
        toggle_startup();
#endif
        int success=scenario==NORMAL || scenario==NO_KEY;
        unsigned attempts=success || (scenario>=WRITE_ERROR && scenario<=CLOSE_ERROR);
        if (writes!=attempts) return 100+scenario;
        if (opens!=closes) return 200+scenario;
        if (home_state.setting_error==success) return 300+scenario;
        if (home_state.prefer_home!=(success ? !shown : shown)) return 400+scenario;
        if (success && value!=!shown) return 500+scenario;
        if (scenario==STALE_ON_OPEN && value==shown) return 600+scenario;
    }
    return 0;
}
