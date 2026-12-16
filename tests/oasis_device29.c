/* Compile the actual blocked dispatch. Capture event arguments in RAM.
 * No platform API, VID or hardware result is supplied. */
#define I30_DEVICE_BUILD 1
#include "../ce_dsp_blocked.c"

static volatile unsigned calls, displays, errors, records;
#ifdef I30_FIELD_DIAGNOSTICS
void i30_field_event(I30FieldDiag *diag, const char *event, uint32_t a, uint32_t b)
{
    volatile uint32_t *record = (volatile uint32_t *)0x24000 + 3 * records;
    if (!diag || !diag->file || records >= 4) {
        errors++;
        return;
    }
    record[0] = (uintptr_t)event;
    record[1] = a;
    record[2] = b;
    records++;
}
#endif

static int software(void *context, uint8_t *bytes, unsigned size, int display)
{
    if (context != bytes || size != 1 || display != 1)
        errors++;
    calls++;
    return -17;
}

static int present(void *context, const I30VideoGeometry *g, const uint8_t *bytes)
{
    displays++;
    return -1;
}

#define PUSH() do { if (i30_dsp_video_push(&v,&b,1,&b,software,present) != -17) return __LINE__; } while (0)
int probe(void)
{
    I30DspVideo v = {0};
    uint8_t b = 0;
    PUSH();
#ifdef I30_FIELD_DIAGNOSTICS
    I30FieldDiag first, second;
    first.file = 0;
    i30_dsp_video_measure(&v,&first);
    PUSH();
    if (records || v.reported) return __LINE__;
    first.file = (CE_HANDLE)1;
    PUSH();
    i30_dsp_video_measure(&v,&first);
    PUSH();
    if (records != 2) return __LINE__;
    second.file = (CE_HANDLE)2;
    i30_dsp_video_measure(&v,&second);
    PUSH();
    if (records != 4 || calls != 5) return __LINE__;
#else
    if (records || calls != 1) return __LINE__;
#endif
    return errors || displays;
}
