#define I30_DEVICE_BUILD
#include <stddef.h>
#include "../ce_aa_field_diag.c"

static uint32_t tick, attributes, debug_count, invalid_line;

uint32_t GetFileAttributesW(const CE_WCHAR *path)
{
    return path[0] == '\\' ? attributes : INVALID_ATTRIBUTES;
}

uint32_t GetTickCount(void) { return tick; }
uint32_t GetIdleTime(void) { return tick / 2; }

void GlobalMemoryStatus(CeMemoryStatus *status)
{
    status->avail_phys = 4096;
    status->total_phys = 8192;
}

void *memset(void *destination, int value, size_t count)
{
    unsigned char *bytes = destination;
    for (size_t i = 0; i < count; ++i)
        bytes[i] = value;
    return destination;
}

void OutputDebugStringW(const CE_WCHAR *text)
{
    unsigned n = 0;
    while (n < EVENT_LINE_CAPACITY && text[n])
        ++n;
    if (n < 2 || n == EVENT_LINE_CAPACITY || text[n - 2] != '\r' || text[n - 1] != '\n')
        invalid_line = 1;
    ++debug_count;
}

int probe(void)
{
    I30FieldDiag diag = {0};
    attributes = INVALID_ATTRIBUTES;
    i30_field_open(&diag);
    i30_field_sample(&diag, 1, 1);
    if (diag.file || debug_count)
        return 1;
    attributes = 0x10;
    i30_field_open(&diag);
    if (diag.file || debug_count)
        return 2;
    attributes = 0x80;
    i30_field_open(&diag);
    tick = 4999;
    i30_field_sample(&diag, 1, 0);
    if (!diag.file || debug_count)
        return 3;
    tick = 5000;
    i30_field_sample(&diag, 2, 0);
    i30_field_event(&diag, "dsp_unverified", 1, 127);
    if (debug_count != 6 || invalid_line)
        return 4;
    diag.bytes = LOG_LIMIT;
    i30_field_event(&diag, "dsp_unverified", 1, 127);
    if (diag.file || debug_count != 6)
        return 5;
    i30_field_close(&diag);
    i30_field_sample(&diag, 4, 1);
    return diag.file || debug_count != 6 ? 6 : 0;
}
