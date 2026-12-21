/* PC overlay, single projection owner. No fallback from LC bytes to PCM. */
#if !defined(OASIS_AUDIO50) || O50_MEDIA_CODEC != 4 || !defined(OASIS_DEV49)
#error PC ADTS overlay only
#endif
CE_HANDLE LoadLibraryW(const CE_WCHAR *);
void (*GetProcAddressW(CE_HANDLE, const CE_WCHAR *))(void);
int FreeLibrary(CE_HANDLE);

typedef struct {
    CE_HANDLE lib;
    int (*start)(const uint8_t *,unsigned);
    int (*step)(const uint8_t *,unsigned,unsigned,int16_t *);
    unsigned (*stop)(void);
    unsigned (*used)(void);
    int active;
} LC50;

static void lc50_stop(LC50 *lc)
{
    if (lc->active) {
        unsigned residual = lc->stop();
        lc->active = 0;
        o50(10,4,0,residual);
    }
}

static int lc50_start(LC50 *lc, const uint8_t *asc)
{
    lc50_stop(lc);
    if (!lc->lib) {
        lc->lib = LoadLibraryW(L"\\DiskA\\Application\\NAVI\\i30lc50.dll");
        if (!lc->lib) return 0;
        lc->start = (int (*)(const uint8_t *,unsigned))GetProcAddressW(lc->lib,L"start50");
        lc->step = (int (*)(const uint8_t *,unsigned,unsigned,int16_t *))GetProcAddressW(lc->lib,L"step50");
        lc->stop = (unsigned (*)(void))GetProcAddressW(lc->lib,L"stop50");
        lc->used = (unsigned (*)(void))GetProcAddressW(lc->lib,L"used50");
    }
    lc->active = lc->start && lc->step && lc->stop && lc->used && !lc->start(asc,2);
    o50(9,4,lc->active,0);
    return lc->active;
}
