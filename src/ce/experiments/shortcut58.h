/* Enhanced Home only. Keep shortcut selection local to this head unit.
 * No driver registration, source changes or transport commands on selection. */
#ifdef OASIS_SETTINGS63
/* Do not reinterpret the retired header action as a map command. */
static const W key58[] = L"FooterShortcut";
enum { SHORTCUT_COUNT58=2 };
#else
static const W key58[] = L"HeaderShortcut";
enum { SHORTCUT_COUNT58=3 };
#endif
static const W *shortcut58(U index)
{
#ifdef OASIS_SETTINGS63
    return index==1 ? L"지도 음량" : L"마이 메뉴";
#else
    return index == 1 ? L"시스템 정보" : index == 2 ? L"설정 관리" : L"연결 관리";
#endif
}

static int read58(void)
{
    H key;
    int32_t rc = RegOpenKeyExW(HOME_USER_REGISTRY,startup_key,0,0,&key);
    if (rc) return rc == 2 ? 0 : -1;
    U type=0, value=3, size=sizeof(value);
    rc=RegQueryValueExW(key,key58,0,&type,&value,&size);
    if (RegCloseKey(key)) return -1;
    if (rc == 2) return 0;
    return !rc && type==REG_DWORD && size==sizeof(value) && value<SHORTCUT_COUNT58 ? (int)value : -1;
}

static int select58(U value)
{
    H key;
    U created;
    int current=read58();
    if (current<0 || current!=settings55.shortcut || value>=SHORTCUT_COUNT58 || !allowed55()) return 0;
    if ((U)current==value) return 1;
    if (RegCreateKeyExW(HOME_USER_REGISTRY,startup_key,0,0,0,0,0,&key,&created)) return 0;
#ifdef OASIS_SETTINGS63
    /* A missing value defaults to My Menu only before the write. */
    U type=0, actual=SHORTCUT_COUNT58, size=sizeof(actual);
    int32_t rc=RegQueryValueExW(key,key58,0,&type,&actual,&size);
    int same=rc==2 ? current==0 :
        !rc && type==REG_DWORD && size==sizeof(actual) && actual==(U)current;
    int saved=0;
    if (same && settings55.shortcut==current && save_guard62() &&
        !RegSetValueExW(key,key58,0,REG_DWORD,&value,sizeof(value))) {
        type=0;
        actual=SHORTCUT_COUNT58;
        size=sizeof(actual);
        saved=!RegQueryValueExW(key,key58,0,&type,&actual,&size) &&
              type==REG_DWORD && size==sizeof(actual) && actual==value;
    }
    if (RegCloseKey(key) || !saved) return 0;
    settings55.shortcut=(int)value;
    return 1;
#else
    int32_t rc=RegSetValueExW(key,key58,0,REG_DWORD,&value,sizeof(value));
    if (RegCloseKey(key) || rc) return 0;
    settings55.shortcut=read58();
    return settings55.shortcut==(int)value;
#endif
}
