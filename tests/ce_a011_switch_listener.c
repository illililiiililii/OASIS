/* ARM only. A mask represents notifications already set when wait starts.
 * Each manual-reset event stays pending until its own successful reset. */
#include "../src/ce/ce_aa_usb_session.c"

static CE_HANDLE handles[PROJECTION_SIGNAL_COUNT];
static unsigned pending, next, selected, invalid, statuses;
static const unsigned *batches;
static const unsigned *expected;

uint32_t WaitForSingleObject(CE_HANDLE object, uint32_t timeout)
{
    if (object != handles[PROJECTION_CANCEL] || timeout)
        invalid = 1;
    return pending & 1U ? 0 : WIN_WAIT_TIMEOUT;
}

uint32_t WaitForMultipleObjects(uint32_t n, const CE_HANDLE *objects, int all, uint32_t timeout)
{
    if (objects != handles || n != PROJECTION_SIGNAL_COUNT || all || timeout != UINT32_MAX ||
        selected || invalid || next >= 8) {
        invalid = 1;
        return PROJECTION_CANCEL;
    }
    if (!pending)
        pending = batches[next++];
    for (unsigned i = 0; i < n; ++i) {
        if (pending & (1U << i)) {
            selected = i;
            return i;
        }
    }
    invalid = 1;
    return PROJECTION_CANCEL;
}

int EventModify(CE_HANDLE event, uint32_t action)
{
    if (action != 2U || !selected || event != handles[selected] || !(pending & (1U << selected))) {
        invalid = 1;
        return 0;
    }
    pending &= ~(1U << selected);
    selected = 0;
    return 1;
}

static void report(void *context, enum I30UsbProjectionStatus status)
{
    if (context != handles || statuses >= 9 || expected[statuses++] != (unsigned)status)
        invalid = 1;
}

struct Replay {
    unsigned batch[8], status[10];
};
static const struct Replay cases[] = {
#include REPLAY_ROWS
};

int exercise(void)
{
    for (unsigned i = 0; i < PROJECTION_SIGNAL_COUNT; ++i)
        handles[i] = (CE_HANDLE)(i + 1U);
    for (unsigned i = 0; i < sizeof(cases) / sizeof(cases[0]); ++i) {
        batches = cases[i].batch;
        expected = cases[i].status;
        pending = next = selected = invalid = statuses = 0;
        wait_for_projection(handles, report, handles);
        if (invalid || selected || !(pending & 1U) || next >= 8 || batches[next] ||
            !statuses || expected[statuses] != UINT32_MAX)
            return i + 1;
    }
    return 0;
}
