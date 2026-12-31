/* OASIS .061 Bluetooth-process experiment. Never open COM4 from Home. */
#include "gd13my_home_radio.h"
#include "gd13my_home_clock.h"
#include "ce_aa_native_win.h"

CE_HANDLE FindWindowW(const CE_WCHAR *, const CE_WCHAR *);
CE_HANDLE GetForegroundWindow(void);
int MultiByteToWideChar(unsigned, unsigned, const char *, int, CE_WCHAR *, int);
extern volatile uint8_t *volatile bt_singleton;
extern void bt_transport(volatile uint8_t *, unsigned, unsigned, unsigned);
typedef struct {
    volatile HomeRadioState *shared;
    volatile uint8_t *last;
    int32_t lock;
    unsigned epoch, playback, peer, last_poll;
    volatile unsigned changed;
    CE_WCHAR caption[HOME_AV_TITLE_CAPACITY];
} BtOwner;
extern BtOwner bt_owner;
_Static_assert(sizeof(BtOwner) <= 192, "BT state overflow");

static volatile uint8_t *field(volatile uint8_t *p, unsigned offset)
{
    return *(volatile uint8_t *volatile *)(p + offset);
}

/* The stock callback has already consumed this string. Keep no device names,
 * phone numbers, raw packets, or cross-process pointers. */
void oasis_bt_metadata(unsigned attr, const char *value)
{
    BtOwner *b = &bt_owner;
    if ((attr != 1 && attr != 2) || !value || InterlockedCompareExchange(&b->lock,1,0))
        return;
    CE_WCHAR decoded[256];
    unsigned n = 0, pos = 0;
    while (n < 256 && value[n]) ++n;
    int count = n && n < 256 ? MultiByteToWideChar(65001,0,value,(int)n,decoded,256) : 0;
#ifdef OASIS_BT85
    /* Compose modern Korean jamo before truncating each field. No code-page
     * guessing, and no joining across a title/artist boundary. */
    int used=0;
    for (int i=0;i<count;++i) {
        unsigned ch=decoded[i];
        if (ch>=0x1100 && ch<=0x1112 && i+1<count &&
            decoded[i+1]>=0x1161 && decoded[i+1]<=0x1175) {
            ch=0xac00+((ch-0x1100)*21+(decoded[++i]-0x1161))*28;
        }
        if (ch>=0xac00 && ch<=0xd7a3 && i+1<count &&
            decoded[i+1]>=0x11a8 && decoded[i+1]<=0x11c2 && (ch-0xac00)%28==0)
            ch+=decoded[++i]-0x11a7;
        decoded[used++]=(CE_WCHAR)ch;
    }
    count=used;
#endif
    if (attr == 2) {
        while (b->caption[pos] && b->caption[pos] != 0x1f) ++pos;
#ifdef OASIS_BT61
        /* An explicitly empty or undecodable artist invalidates only that
         * field. Keep the title, never append the previous track's artist. */
        if (!pos) goto done;
        if (!count || pos >= HOME_AV_TITLE_CAPACITY-2) {
            if (b->caption[pos]) {
                b->caption[pos]=0;
                b->changed=1;
            }
            goto done;
        }
#else
        if (!pos || !count || pos >= HOME_AV_TITLE_CAPACITY-2) goto done;
#endif
        b->caption[pos++] = 0x1f;
    }
    for (int i=0; i<count && pos < HOME_AV_TITLE_CAPACITY-1; ++i)
        b->caption[pos++] = decoded[i] < 32 ? L' ' : decoded[i];
    if (pos && b->caption[pos-1] >= 0xd800 && b->caption[pos-1] <= 0xdbff) --pos;
    b->caption[pos] = 0;
    b->changed = 1;
done:
    InterlockedExchange(&b->lock,0);
}

static unsigned playback(volatile uint8_t *m)
{
    if (!m || m[0xc18] != 1 || m[0xc1b] != 1 || !field(m,0x2bac) || !field(m,0x2bd0)) return 0;
    volatile uint8_t *s = field(m,0x2bbc), *route = field(m,0x2bc4);
    /* Preserve stock 0x73e24 rejection and avoid its popup side effects. */
    if (!s || !route || !s[0x3ec] || s[0x3ee] || s[0x3f1] || route[0x237]) return 0;
    unsigned state = s[0x404];
    return state == 1 ? HOME_AV_PLAYING : state == 2 ? HOME_AV_PAUSED : 0;
}

/* AV and Home own these fields. A blocking window query can span a
 * source switch or panel teardown while the phone keeps playing. */
static int same_home_media(volatile HomeRadioState *v, unsigned owner, unsigned epoch, unsigned state)
{
    unsigned controls = v->controls;
    return v->window == owner &&
           (controls & (HOME_AV_SOURCE_MASK | HOME_AV_STATUS_MASK)) ==
               (HOME_AV_BT | HOME_AV_MEDIA_READY | state) &&
           (controls >> 22) == (epoch & 1023);
}

void oasis_bt_poll(void)
{
    BtOwner *b = &bt_owner;
    volatile HomeRadioState *v = b->shared;
    unsigned now = GetTickCount();
    if (!v) {
        if (now - b->last_poll < 500) return;
        b->last_poll = now;
        CE_HANDLE h = CreateFileMappingW((CE_HANDLE)-1,0,4,0,sizeof(*v),I30_HOME_RADIO_MAPPING);
        if (!h) return;
        b->shared = v = MapViewOfFile(h,2,0,0,sizeof(*v));
        CloseHandle(h);
        if (!v) return;
        b->epoch = v->bt_epoch + 1U;
        InterlockedExchange(&v->bt_command,0);
    }
    if (InterlockedCompareExchange(&b->lock,1,0)) return;
    volatile uint8_t *m = bt_singleton;
    unsigned state = playback(m), peer = m ? m[0xbb4] : 0xff;
    int switched = b->last != m || b->peer != peer;
    int discard_caption = !state || switched || m[0x2a49] != 1;
    if (switched || state != b->playback || b->changed || now - b->last_poll > 1000 ||
        (discard_caption && b->caption[0])) {
        if (!++b->epoch) ++b->epoch;
    }
    if (discard_caption) b->caption[0] = 0;
    int caption_present = b->caption[0] != 0;
    b->changed = 0;
    b->last = m;
    b->peer = peer;
    b->playback = state;
    b->last_poll = now;
    unsigned epoch = b->epoch;
    unsigned seq = ((unsigned)v->bt_sequence + 1U) | 1U;
    InterlockedExchange(&v->bt_sequence,seq);
    v->bt_state = state;
    v->bt_seen = now;
    v->bt_epoch = epoch;
    for (unsigned i=0; i<HOME_AV_TITLE_CAPACITY; ++i) {
        v->bt_caption[i] = b->caption[i];
        if (!b->caption[i]) break;
    }
    InterlockedExchange(&v->bt_sequence,seq+1U);
    InterlockedExchange(&b->lock,0);
    if (!v->bt_command) return;
    unsigned expected = v->bt_requested, owner = v->bt_owner, tick = v->bt_deadline_start;
    unsigned front = v->bt_dispatch_front;
    int cmd = InterlockedExchange(&v->bt_command,0);
    if (!cmd || !state || !owner || expected != epoch ||
        !same_home_media(v,owner,epoch,state) ||
        (uintptr_t)FindWindowW(I30_HOME_PANEL_CLASS,0) != owner ||
        !front || (uintptr_t)GetForegroundWindow() != front || FindWindowW(I30_HOME_PROJECTION_CLASS,0) ||
        !i30_stock_display_safe() || GetTickCount()-tick > 750 ||
        bt_singleton != m || m[0xbb4] != peer || playback(m) != state || b->changed ||
        (caption_present && m[0x2a49] != 1) ||
        !same_home_media(v,owner,epoch,state) || v->bt_sequence != (int32_t)(seq+1U))
        return;
    unsigned action = cmd == HOME_AV_PREVIOUS ? 5 : cmd == HOME_AV_NEXT ? 4 :
        cmd == HOME_AV_PLAY_PAUSE ? (state == HOME_AV_PLAYING ? 2 : 1) : 0;
    if (action) {
        /* Invalidate the pre-command observation. A second tap cannot reuse
         * it while the stock owner is processing the key. */
        InterlockedExchange(&v->bt_sequence,seq+2U);
        if (!++b->epoch) ++b->epoch;
        bt_transport(m,0,action,1);
    }
}
