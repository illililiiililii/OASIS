/* Enhanced COW UI only. Observations have no authority over AA or the amplifier. */
enum { PANEL61_AUDIO=8, PANEL61_IMPORT=9 };
static int event61(const W *name)
{
    H handle=CreateEventW(0,1,0,name);
    if (!handle) return -1;
#ifdef OASIS_ROUTE78
    U wait=GetLastError()==CE_ERROR_ALREADY_EXISTS ? WaitForSingleObject(handle,0) : 258u;
    int signaled=wait==CE_WAIT_OBJECT_0 ? 1 : wait==258u ? 0 : -1;
#else
    int signaled=GetLastError()==CE_ERROR_ALREADY_EXISTS &&
                 WaitForSingleObject(handle,0)==CE_WAIT_OBJECT_0;
#endif
    CloseHandle(handle);
    return signaled;
}

static int observe61(void)
{
    int ready=event61(L"OASIS.61.Service");
    if (ready<=0) return ready<0 ? 4 : 0;
    int sw=event61(L"OASIS.61.SW"), dsp=event61(L"OASIS.61.DSP");
    if (sw<0 || dsp<0 || (sw && dsp) || event61(L"OASIS.61.Service")!=1) return 4;
    return dsp ? 3 : sw ? 2 : 1;
}

/* One private DWORD. Bits 0..1 reverse mode, 2..3 reduction step,
 * 4 privacy preference. Never persist live routing, call or sleep state. */
static const W routing_key61[]=L"AudioPreview61";
static int read_route61(void)
{
    H key;
    int32_t rc=RegOpenKeyExW(HOME_USER_REGISTRY,startup_key,0,0,&key);
    if (rc) return rc==2 ? 0 : -1;
    U type=0,value=0,size=sizeof(value);
    rc=RegQueryValueExW(key,routing_key61,0,&type,&value,&size);
    if (RegCloseKey(key)) return -1;
    if (rc==2) return 0;
    if (rc || type!=REG_DWORD || size!=sizeof(value) ||
        (value & ~31U)!=0x61310000U || (value&3)==3) return -1;
    return (int)(value&31);
}

static int save61(int value)
{
    Settings55 *s=&settings55;
    if(value<0 || value>31 || (value&3)==3 || s->thread || s->routing61<0 ||
       !allowed55() || read_route61()!=s->routing61)return 0;
    U v=(U)value;
    H key;
    U created;
    v|=0x61310000U;
    if (RegCreateKeyExW(HOME_USER_REGISTRY,startup_key,0,0,0,0,0,&key,&created)) return 0;
    int rc=RegSetValueExW(key,routing_key61,0,REG_DWORD,&v,sizeof(v));
    int closed=RegCloseKey(key);
    s->routing61=read_route61();
    return !closed && !rc && s->routing61==(int)(v&31);
}
static int choose61(U row)
{
    Settings55 *s=&settings55;
    int old=s->routing61;
    if (s->thread || row>3 || old<0)return 0;
    if (row==3) {
        if(!allowed55() || read_route61()!=old)return 0;
        s->sleep_preview=!s->sleep_preview;
        return 1;
    }
    if(row==0)return save61((old&~3)|(((old&3)+1)%3));
    if(row==1)return (old&3)==1 && save61((old&~12)|((old+4)&12));
    return save61(old^16);
}
