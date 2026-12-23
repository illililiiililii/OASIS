#define I30_NATIVE_TLS 1
#include "../src/ce/ce_aa_usb_client.c"

#ifdef OASIS_STAGE64
void o50(unsigned a,unsigned b,unsigned c,unsigned d) {}
#endif
static unsigned elapsed, sleeps, checks, closes, cancel, polls;
static unsigned gate_closed, cancel_on_complete, cancel_on_close;
static unsigned received = 512;

void OutputDebugStringW(const CE_WCHAR *text) { (void)text; }
uint32_t WaitForSingleObject(CE_HANDLE h, uint32_t ms)
{
    return gate_closed || (cancel && sleeps) ? 0 : WAIT_TIMEOUT;
}
uint32_t GetTickCount(void) { return elapsed; }
void Sleep(uint32_t ms) { elapsed += ms; ++sleeps; }

static int complete(CE_HANDLE h)
{
    int done = ++checks == 3;
    if (done && cancel_on_complete)
        gate_closed = 1;
    return done;
}
static int status(CE_HANDLE h, uint32_t *length, uint32_t *error)
{
    *length = received;
    *error = 0;
    return 1;
}
static int close_transfer(CE_HANDLE h)
{
    ++closes;
    if (cancel_on_close)
        gate_closed = 1;
#ifdef OASIS_PCM_WINDOW
    if (cancel_on_close == 2) return 0;
#endif
    return 1;
}
static int poll_input(void *ctx) { ++polls; return 1; }

static int verify(unsigned stage, int reading, unsigned first, int abort)
{
    static const UsbFunctions api = {.complete = complete, .status = status, .close_transfer = close_transfer};
    UsbLink link = {.api = &api, .stage = stage, .timeout = 100, .poll = poll_input};
    elapsed = sleeps = checks = closes = polls = 0;
    cancel = abort;
    int got = finish(&link, (CE_HANDLE)1, 512, reading, reading ? USB_TRANSFER_BULK_IN : USB_TRANSFER_BULK_OUT);
    unsigned second = 10;
#ifdef OASIS_PACE51
    if (stage == USB_STAGE_VIDEO) second = first = 1;
#endif
    return got == (abort ? -1 : 512) && closes == 1 && sleeps == (abort ? 1 : 2) &&
           polls == (reading ? sleeps : 0) && elapsed == first + (abort ? 0 : second);
}

#ifdef OASIS_PACE51
static int pending(CE_HANDLE h) { return ++checks == 6; }
static int backoff(void)
{
    static const UsbFunctions api = {.complete=pending,.status=status,.close_transfer=close_transfer};
    UsbLink link = {.api=&api,.stage=USB_STAGE_VIDEO,.timeout=100,.poll=poll_input};
    elapsed=sleeps=checks=closes=polls=cancel=0;
    received=512;
    return finish(&link,(CE_HANDLE)1,512,1,USB_TRANSFER_BULK_IN)==512 &&
           closes==1 && sleeps==5 && polls==5 && elapsed==1+1+3+10+10;
}
#endif

static int cancel_completed_transfer(void)
{
    static const UsbFunctions api = {.complete = complete, .status = status, .close_transfer = close_transfer};
    for (unsigned kind = USB_TRANSFER_CONTROL; kind <= USB_TRANSFER_BULK_OUT; ++kind) {
        int reading = kind == USB_TRANSFER_BULK_IN;
        for (unsigned after_completion = 0; after_completion <= 1; ++after_completion) {
            UsbLink link = {.api = &api, .stage = USB_STAGE_VERSION, .timeout = 100};
            elapsed = sleeps = checks = closes = cancel = gate_closed = 0;
            cancel_on_complete = !after_completion;
            cancel_on_close = after_completion;
            int got = finish(&link, (CE_HANDLE)1, 512, reading, kind);
            if (got != -1 || !gate_closed || closes != 1 || checks != 3)
                return 0;
            gate_closed = cancel_on_complete = cancel_on_close = 0;
            if (!verify(USB_STAGE_VERSION, reading, 10, 0))
                return 0;
        }
    }
    return 1;
}

#if defined(I30_VIDEO_BATCH_READ) || defined(OASIS_PCM_WINDOW)
static uint8_t batch[USB_BATCH_BYTES], data[8192];
static unsigned requested;
static CE_HANDLE bulk(CE_HANDLE h, UsbNotify n, void *ctx, uint32_t flags, uint32_t size,
                      void *dst, uint32_t pa)
{
    requested = size;
    if (!(flags & USB_SHORT_TRANSFER_OK))
        return 0;
    for (unsigned i = 0; i < size; ++i)
        ((uint8_t *)dst)[i] = (uint8_t)(i + 1);
    return (CE_HANDLE)1;
}

static int batch_case(unsigned stage, int available, unsigned capacity, unsigned request, unsigned actual)
{
    static const UsbFunctions api = {.complete = complete, .status = status,
                                     .close_transfer = close_transfer, .bulk_transfer = bulk};
    UsbLink link = {.api = &api, .stage = stage, .timeout = 100, .read_size = 512};
#ifdef OASIS_TAIL59
    link.packet59 = available == 3 ? 512 : 64;
#endif
    link.batch = available ? batch : 0;
    cancel = elapsed = sleeps = checks = closes = requested = 0;
    received = actual;
    data[capacity] = 0x55;
#ifdef OASIS_PCM_WINDOW
    int got = available == 2 ? read_link(&link, data, capacity) : read_pcm(&link, data, capacity);
#else
    int got = read_link(&link, data, capacity);
#endif
    if (requested != request || closes != 1 || data[capacity] != 0x55)
        return 0;
    if (actual > request)
        return got == -1;
    if (got != (int)(actual > capacity ? capacity : actual))
        return 0;
    for (int i = 0; i < got; ++i)
        if (data[i] != (uint8_t)(i + 1))
            return 0;
    if (actual > capacity) {
        unsigned rest=actual-capacity;
        if (read_link(&link,data,1)!=1 || data[0]!=(uint8_t)(capacity+1)) return 0;
        if (rest>1 && read_link(&link,data+1,rest-1)!=(int)rest-1) return 0;
        for (unsigned i=0;i<rest;++i)
            if (data[i]!=(uint8_t)(capacity+1+i)) return 0;
        if (closes!=1 || link.offset!=link.used) return 0;
    }
    return 1;
}
#endif

int exercise(void)
{
#ifdef OASIS_PACE51
    if (!backoff()) return 5;
#ifdef OASIS_TAIL59
    if (!batch_case(USB_STAGE_VIDEO,3,512,512,512) ||
        !batch_case(USB_STAGE_VIDEO,3,513,1024,1024) ||
        !batch_case(USB_STAGE_VIDEO,3,903,1024,903) ||
        !batch_case(USB_STAGE_VIDEO,3,904,1024,512) ||
        !batch_case(USB_STAGE_VIDEO,3,904,1024,1025) ||
        !batch_case(USB_STAGE_VIDEO,3,1024,1024,1024) ||
        !batch_case(USB_STAGE_VIDEO,3,1535,1536,1536) ||
        !batch_case(USB_STAGE_VIDEO,3,4095,4096,4096) ||
        !batch_case(USB_STAGE_TLS,3,903,512,512)) return 6;
#endif
#endif
#ifdef I30_VIDEO_FAST_POLL
    const unsigned first = 1;
#else
    const unsigned first = 10;
#endif
#ifdef OASIS_PCM_WINDOW
    if (!batch_case(USB_STAGE_VIDEO, 2, 4096, 512, 512)) return 2;
#endif
#if defined(I30_VIDEO_BATCH_READ) || defined(OASIS_PCM_WINDOW)
    if (!batch_case(USB_STAGE_TLS, 1, 4096, 512, 512) ||
        !batch_case(USB_STAGE_VIDEO, 0, 4096, 512, 512) ||
        !batch_case(USB_STAGE_VIDEO, 1, 4, 512, 512) ||
        !batch_case(USB_STAGE_VIDEO, 1, 1023, 512, 512) ||
        !batch_case(USB_STAGE_VIDEO, 1, 1535, 1024, 987) ||
        !batch_case(USB_STAGE_VIDEO, 1, 4096, 4096, 4097) ||
        !batch_case(USB_STAGE_VIDEO, 1, 8191, USB_BATCH_BYTES, USB_BATCH_BYTES) ||
        !batch_case(USB_STAGE_VIDEO, 1, 8191, USB_BATCH_BYTES, 512) ||
        !batch_case(USB_STAGE_VIDEO, 1, 8191, USB_BATCH_BYTES, USB_BATCH_BYTES + 1))
        return 1;
#ifdef OASIS_PCM_WINDOW
    static const UsbFunctions api = {.complete = complete, .status = status,
                                     .close_transfer = close_transfer, .bulk_transfer = bulk};
    UsbLink link = {.api = &api, .stage = USB_STAGE_VIDEO, .timeout = 100, .read_size = 512,
                    .batch = batch};
    cancel = 1;
    cancel_on_close = 2;
    elapsed = sleeps = checks = closes = requested = 0;
    if (read_pcm(&link, data, USB_BATCH_BYTES) != -1 || closes != 1 || link.batch || requested != USB_BATCH_BYTES)
        return 3;
    cancel = gate_closed = cancel_on_close = 0;
#ifdef OASIS_OVERLAP64
    link.batch = batch;
    received = 361;
    elapsed = sleeps = checks = closes = requested = 0;
    if (read_pcm(&link,data,361)!=361 || !link.next_in || closes!=1 || requested!=512)
        return 4;
    received = 209;
    checks = requested = 0;
    if (read_link(&link,data,4)!=4 || requested || closes!=2 || link.next_in ||
        read_link(&link,data+4,205)!=205 || requested || closes!=2)
        return 5;
    for (int j=0;j<209;j++) if(data[j]!=j+1)return 6;
    received = 125;
    checks = 0;
    if(read_pcm(&link,data,125)!=125 || !link.next_in)return 7;
    cancel=1;cancel_on_close=2;checks=sleeps=0;
    if(read_link(&link,data,4)!=-1 || link.next_in || link.batch)return 8;
    cancel=gate_closed=cancel_on_close=0;
#endif
#endif
    received = 512;
#endif
    return !cancel_completed_transfer() || !verify(USB_STAGE_VERSION, 1, 10, 0) || !verify(USB_STAGE_TLS, 1, 10, 0) ||
           !verify(USB_STAGE_VIDEO, 0, 10, 0) || !verify(USB_STAGE_VIDEO, 1, first, 0) ||
           !verify(USB_STAGE_VIDEO, 1, first, 1);
}
