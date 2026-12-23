/* Enhanced Home only. Keep shortcut selection local to this head unit.
 * No driver registration, source changes or transport commands on selection. */
static const W key58[] = L"HeaderShortcut";
static const W *shortcut58(U index)
{
#ifdef OASIS_SETTINGS63
    if(index==2)return L"표시 안 함"; /* Retire the settings link without rewriting its DWORD. */
#endif
    return index == 1 ? L"시스템 정보" : index == 2 ? L"설정 관리" : L"연결 관리";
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
    return !rc && type==REG_DWORD && size==sizeof(value) && value<3 ? (int)value : -1;
}

static int select58(U value)
{
    H key;
    U created;
    int current=read58();
    if (current<0 || current!=settings55.shortcut || value>2 || !allowed55()) return 0;
    if ((U)current==value) return 1;
    if (RegCreateKeyExW(HOME_USER_REGISTRY,startup_key,0,0,0,0,0,&key,&created)) return 0;
    int32_t rc=RegSetValueExW(key,key58,0,REG_DWORD,&value,sizeof(value));
    if (RegCloseKey(key) || rc) return 0;
    settings55.shortcut=read58();
    return settings55.shortcut==(int)value;
}
