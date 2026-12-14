/* Isolated emulator test. No AA identity, media access, file or registry writes.
 * The test workspace stages a hash-pinned pair. Never ship either binary. */
#include "../src/ce/ce_minimal.h"
#include "ff9_fixture.h"

extern CE_HANDLE LoadLibraryW(const CE_WCHAR *);
extern int FreeLibrary(CE_HANDLE);
extern void *GetProcAddressW(CE_HANDLE, const CE_WCHAR *);
extern void *LocalAlloc(unsigned, unsigned);
extern void *LocalFree(void *);
extern int IsProcessorFeaturePresent(unsigned);
extern void Sleep(unsigned);

typedef int (*open_fn)(void);
typedef int (*step_fn)(const uint8_t *, int, unsigned *);
typedef int (*pack_fn)(uint8_t *, unsigned, unsigned);
typedef int (*close_fn)(void);
#define W(s) ((const CE_WCHAR *)L##s)
#define LOG(s) OutputDebugStringW(W("FF9: " s "\r\n"))

static void result(unsigned code)
{
    static CE_WCHAR msg[] = {'F','F','9',':',' ','r','c','=','0','0','\r','\n',0};
    msg[8] += (CE_WCHAR)(code / 10);
    msg[9] += (CE_WCHAR)(code % 10);
    OutputDebugStringW(msg);
}

static unsigned crc(unsigned state, const uint8_t *p, unsigned n)
{
    while (n--)
        state = crc_table[(state ^ *p++) & 255U] ^ (state >> 8);
    return state;
}

static int check_picture(const unsigned *p, unsigned index)
{
    unsigned state = ~0U;
    if (p[0] != 800 || p[1] != 480)
        return 0;
    for (unsigned i=0; i<3; ++i) {
        unsigned width = i ? 400 : 800, rows = i ? 240 : 480;
        unsigned pitch = p[i+5];
        if (!p[i+2] || pitch < width || pitch > 4096 ||
            p[i+2] > UINT32_MAX - rows * pitch)
            return 0;
        for (unsigned y=0; y<rows; ++y)
            state = crc(state, (const uint8_t *)(p[i+2]+y*pitch), width);
    }
    return ~state == expected_i420[index];
}

static unsigned probe(void)
{
#if !defined(FF9_LOAD_FIRST) && !defined(FF9_SCALAR)
    if (!IsProcessorFeaturePresent(I30_PF_ARM_NEON))
        return 10;
    LOG("NEON reported");
#endif
#ifdef FF9_SCALAR
    CE_HANDLE module = LoadLibraryW(W("\\DiskA\\Application\\NAVI\\i30sf9.dll"));
#else
    CE_HANDLE module = LoadLibraryW(W("\\DiskA\\Application\\NAVI\\i30ff9.dll"));
#endif
    if (!module)
        return 11;
    LOG("DLL loaded");
    open_fn start = (open_fn)GetProcAddressW(module, W("decoder_open"));
    step_fn step = (step_fn)GetProcAddressW(module, W("decoder_step"));
    close_fn stop = (close_fn)GetProcAddressW(module, W("decoder_close"));
    pack_fn pack = (pack_fn)GetProcAddressW(module, W("decoder_pack"));
    unsigned rc = 12;
    if (start && step && stop && pack) {
        LOG("exports resolved");
#ifdef FF9_LOAD_FIRST
        if (!IsProcessorFeaturePresent(I30_PF_ARM_NEON))
            return FreeLibrary(module) ? 10 : 20;
        LOG("NEON reported");
#endif
        uint8_t *uyvy = LocalAlloc(0, 768000);
        rc = 13;
        if (uyvy) {
            rc = 0;
            for (unsigned session=0; session<2 && !rc; ++session) {
                LOG("opening");
                if (start() != 0)
                    rc = 14;
                for (unsigned i=0; i<2 && !rc; ++i) {
                    unsigned planes[8];
                    if (step(inputs[i], lengths[i], planes) != 0)
                        rc = 15;
                    else if (!check_picture(planes, i))
                        rc = 16;
                    else if (!pack(uyvy, 768000, 1600) ||
                             ~crc(~0U, uyvy, 768000) != expected_uyvy[i])
                        rc = 17;
                    else {
                        LOG("I420 UYVY match");
                        Sleep(1);
                    }
                }
                if (stop() && !rc)
                    rc = 18;
            }
            if (LocalFree(uyvy) && !rc)
                rc = 19;
        }
    }
    if (!FreeLibrary(module) && !rc)
        rc = 20;
    return rc;
}

void i30_ce_entry(void)
{
    LOG("entry");
    unsigned code = probe();
    result(code);
    ExitThread(code);
}
