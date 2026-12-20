/* Read-only .061 preflight. Calendar range inherited from the bench policy.
 * No PC time, RTC writes or TLS overrides. 2026..2044 contains no century. */
#ifndef OASIS_PREFLIGHT_CLOCK_H
#define OASIS_PREFLIGHT_CLOCK_H
static bool preflight_seconds(const SYSTEMTIME &t, DWORD &result)
{
    static const unsigned days[] = {31,28,31,30,31,30,31,31,30,31,30,31};
    if (t.wYear < 2026 || t.wYear > 2044 || t.wMonth < 1 || t.wMonth > 12 ||
        t.wHour > 23 || t.wMinute > 59 || t.wSecond > 59 || t.wMilliseconds > 999)
        return false;
    const unsigned leap = (t.wYear % 4 == 0);
    if (!t.wDay || t.wDay > days[t.wMonth-1] + (t.wMonth == 2 && leap)) return false;
    DWORD d = t.wDay-1;
    for (unsigned y=2026; y<t.wYear; ++y) d += 365 + (y%4 == 0);
    for (unsigned m=1; m<t.wMonth; ++m) d += days[m-1] + (m == 2 && leap);
    result = ((d*24 + t.wHour)*60 + t.wMinute)*60 + t.wSecond;
    return true;
}

/* Use coarse seconds for CE clocks that do not expose sub-second precision.
 * A short or suspended measurement is inconclusive. This detects jumps,
 * not an incorrect absolute UTC offset or failed power-off retention. */
static bool preflight_elapsed(const SYSTEMTIME &start, const SYSTEMTIME &end,
                              DWORD start_tick, DWORD end_tick)
{
    DWORD a, b;
    DWORD ms = end_tick - start_tick;
    if (!preflight_seconds(start,a) || !preflight_seconds(end,b) || b <= a ||
        ms < 2000 || ms > 1800000 || b-a > 1802) return false;
    DWORD advanced = (b-a)*1000;
    return advanced <= ms+2000 && ms <= advanced+2000;
}
#endif
