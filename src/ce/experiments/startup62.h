/* Included by GDdNavi on its settings thread. All reads refer to the
 * existing Home/StartOnHome DWORD. No new registry or file ABI. */
#if !defined(OASIS_HOME62) || !defined(OASIS_HOME61)
#error startup62 requires the enhanced 61 settings UI
#endif

static int startup55(void);

static int save_guard62(void)
{
    return !settings55.thread && home_state.prefer_home <= 1 && allowed55() &&
           startup55() == (int)home_state.prefer_home;
}

static void toggle_startup(void)
{
    HomeState *h = &home_state;
    const uint32_t shown = h->prefer_home, next = !shown;
    CE_HANDLE key;
    uint32_t disposition;
    h->setting_error = 1;
    if (!save_guard62() ||
        RegCreateKeyExW(HOME_USER_REGISTRY,startup_key,0,0,0,0,0,&key,&disposition))
        return;

    /* The value or recovery markers may change while we acquire the key.
     * Recheck the displayed value on this handle. Missing means Home.
     * After a write, only an explicitly read DWORD confirms it. */
    uint32_t type=0, value=2, size=sizeof(value);
    int32_t rc=RegQueryValueExW(key,startup_value,0,&type,&value,&size);
    int same=rc==2 ? shown==1 :
        !rc && type==REG_DWORD && size==sizeof(value) && value==shown;
    int saved=0;
    if (same && h->prefer_home==shown && !settings55.thread && allowed55() &&
        !RegSetValueExW(key,startup_value,0,REG_DWORD,&next,sizeof(next))) {
        value=2;
        type=0;
        size=sizeof(value);
        saved=!RegQueryValueExW(key,startup_value,0,&type,&value,&size) &&
              type==REG_DWORD && size==sizeof(value) && value==next;
    }
    /* A failed close or read-back leaves state uncertain. Never compensate
     * with another write, which might undo someone else's newer choice. */
    if (RegCloseKey(key) || !saved)
        return;
    h->prefer_home=next;
    h->setting_error=0;
    if (h->panel)
        InvalidateRect(h->panel,&shortcuts[STARTUP_ACTION-1],0);
}
