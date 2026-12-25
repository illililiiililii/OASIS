/* PC-only ARM fixture. No real bus, no production callback invoked. */
#define I30_NATIVE_TLS 1
#define OASIS_PACE51
#define OASIS_STAGE64
#define OASIS_FUSION58
#define OASIS_OVERLAP64
#define OASIS_NOTIFY65
#define OASIS_DUPLEX65
#include "../src/ce/ce_aa_usb_client.c"

enum Mode { EARLY, LATE, BEFORE_STATUS, STOP_FIRST, NO_SIGNAL, FAILED_WAIT,
            FAILED_CLOSE, TOO_LONG, DRIVER_ERROR, POLL_STOP, NO_HANDLE };
static enum Mode mode;
static unsigned elapsed, waits, status_calls, closes, polls, submissions;
static unsigned signalled, completed, quarantines, bad;
static unsigned length;
static uint8_t batch[USB_BATCH_BYTES], data[512];
static Out65 in, out;
static CE_HANDLE *event_ptr;
static void *dma;

void o50(unsigned kind,unsigned dir,unsigned val,unsigned unused)
{
    if(kind==81 && dir==1 && val) ++quarantines;
}
void OutputDebugStringW(const CE_WCHAR *text) {}
uint32_t GetTickCount(void) { return elapsed; }
void Sleep(uint32_t ms) { elapsed+=ms; }

uint32_t WaitForSingleObject(CE_HANDLE handle,uint32_t ms)
{
    if(handle==(CE_HANDLE)3) return mode==STOP_FIRST && submissions ? 0 : WAIT_TIMEOUT;
    if(handle!=(CE_HANDLE)1) ++bad;
    if(ms) {
        ++waits;
        elapsed+=ms;
        if(mode==FAILED_WAIT) return 0xffffffffU;
        if(mode!=NO_SIGNAL) signalled=1;
    }
    if(!signalled) return WAIT_TIMEOUT;
    signalled=0;
    return 0;
}
static int ready(CE_HANDLE h)
{
    if(mode==BEFORE_STATUS && !completed++) return 0;
    return 1;
}
static int status(CE_HANDLE h,uint32_t *size,uint32_t *err)
{
    ++status_calls;
    *size=mode==TOO_LONG ? 513 : length;
    *err=mode==DRIVER_ERROR;
    return 1;
}
static int release(CE_HANDLE h) { ++closes; return mode!=FAILED_CLOSE; }
static int poll(void *ctx) {
    ++polls;
#ifdef OASIS_PEER70
    if(mode==POLL_STOP && submissions==3 && completed==70) signalled=1;
#endif
    return mode!=POLL_STOP;
}
static CE_HANDLE bulk(CE_HANDLE pipe,UsbNotify notify,void *arg,uint32_t flags,
                      uint32_t bytes,void *buf,uint32_t phy)
{
    ++submissions;
    if((uintptr_t)notify!=0xc0632070U || arg!=&in.event || bytes!=512 ||
        buf!=batch || !(flags&USB_NO_WAIT) || !(flags&USB_IN)) ++bad;
    if(mode==NO_HANDLE) return 0;
    event_ptr=arg;
    dma=buf;
    for(unsigned j=0;j<512;++j) batch[j]=(uint8_t)(j+submissions);
    signalled=(mode==EARLY || mode==BEFORE_STATUS);
    return (CE_HANDLE)4;
}

int exercise(void)
{
    static const UsbFunctions api={.complete=ready,.status=status,
                                   .close_transfer=release,.bulk_transfer=bulk};
    for(mode=EARLY;mode<=NO_HANDLE;mode++){
        in.event=(CE_HANDLE)1;
        out.event=(CE_HANDLE)2;
        UsbLink link={.api=&api,.in65=&in,.out65=&out,.stage=USB_STAGE_VIDEO,
                      .batch=batch,.stop=(CE_HANDLE)3,.read_size=512,.timeout=20,.poll=poll};
        elapsed=waits=status_calls=closes=polls=submissions=signalled=completed=quarantines=0;
        data[0]=0xff;
        length=237;
        int result=read_link(&link,data,4);
        if(bad || link.out65!=&out || out.event!=(CE_HANDLE)2 || submissions!=1) return 1;
        if(closes!=(mode!=NO_HANDLE)) return 2;
        if(mode<=BEFORE_STATUS){
            if(result!=4 || status_calls!=1 || quarantines || !link.batch || !link.in65) return 3;
#ifdef OASIS_BORROW83
            if(!link.borrowed83 || link.used!=237 || link.offset!=4 || link.staged[0]) return 25;
#elif defined(OASIS_PREFIX81)
            if(link.used!=233 || link.offset || link.staged[0]!=5) return 20;
#endif
            if(read_link(&link,data+4,233)!=233 || submissions!=1) return 4;
            for(unsigned j=0;j<237;++j) if(data[j]!=(uint8_t)(j+1)) return 5;
            if(mode==EARLY && (waits || polls)) return 6;
            if(mode==LATE && (!waits || !polls)) return 7;
            if(mode==BEFORE_STATUS && (completed!=2 || !elapsed)) return 8;
            if(read_pcm(&link,data,237)!=237 || !link.next_in || submissions!=3) return 9;
#ifdef OASIS_PREFIX81
            for(unsigned j=0;j<237;++j) if(data[j]!=(uint8_t)(j+2)) return 21;
            if(mode==EARLY) {
                length=512;
#ifdef OASIS_BORROW83
                if(read_link(&link,data,1)!=1 || link.next_in || !link.borrowed83 ||
                   link.used!=512 || link.offset!=1 || submissions!=3 || closes!=3) return 26;
                if(read_pcm(&link,data+1,200)!=200 || link.next_in || submissions!=3) return 27;
                if(read_link(&link,data+201,311)!=311 || link.borrowed83 || submissions!=3) return 28;
#else
                if(read_link(&link,data,1)!=1 || link.next_in || link.used!=511 ||
                   link.offset || link.staged[0]!=4 || submissions!=3 || closes!=3) return 22;
                batch[1]=0;
                if(read_link(&link,data+1,511)!=511 || submissions!=3) return 23;
#endif
                for(unsigned j=0;j<512;++j) if(data[j]!=(uint8_t)(j+3)) return 24;
#ifdef OASIS_BORROW83
                /* A short consumer must not start a new IN until the final
                 * byte. The mock writes its next packet at submit time. */
                for(unsigned i=0;i<16;i++) {
                    if(read_link(&link,data,1)!=1 || !link.borrowed83 || link.next_in) return 29;
                    unsigned owner=submissions;
                    if(read_pcm(&link,data+1,505)!=505 || !link.borrowed83 ||
                       link.next_in || owner!=submissions) return 30;
                    if(read_pcm(&link,data+506,6)!=6 || link.borrowed83 ||
                       !link.next_in || owner+1!=submissions) return 31;
                    for(unsigned j=0;j<512;j++) if(data[j]!=(uint8_t)(j+owner)) return 32;
                }
                if(read_link(&link,data,512)!=512 || link.next_in || link.borrowed83 ||
                   closes!=submissions) return 33;
#endif
                continue;
            }
#endif
            /* A pending read owns batch. Stop polling it before its event. */
            signalled=0;
            enum Mode saved=mode;
            mode=POLL_STOP;
#ifdef OASIS_PEER70
            if(saved==LATE){
                completed=70;
                if(read_link(&link,data,4)!=-1 || link.next_in || !link.batch || link.in65!=&in ||
                   quarantines || closes!=3 || submissions!=3 || signalled) return 19;
                mode=saved;
                continue;
            }
#endif
            if(read_link(&link,data,4)!=-1 || link.next_in || link.batch || link.in65 ||
               quarantines!=1 || closes!=3 || submissions!=3) return 10;
            mode=saved;
        } else {
            if(result!=-1 || data[0]!=0xff) return 11;
            if(mode==STOP_FIRST || mode==FAILED_WAIT || mode==NO_SIGNAL || mode==POLL_STOP){
                if(link.in65 || link.batch || status_calls || quarantines!=1) return 12;
                if(mode==NO_SIGNAL && elapsed<link.timeout) return 13;
                /* Close returned success but a delayed OS callback would
                 * still see the old argument, never the OUT event. */
                if(event_ptr!=&in.event || *event_ptr!=(CE_HANDLE)1 || dma!=batch) return 14;
                /* Delayed completion after the CANCEL path returned. Isolate
                 * the retired event and DMA even from a subsequent session. */
                Out65 fresh={.event=(CE_HANDLE)5};
                uint8_t next[512];
                next[0]=0;
                link.batch=next;
                link.in65=&fresh;
                ((uint8_t*)dma)[0]=0x87;
                if(*event_ptr==link.in65->event || link.out65->event==*event_ptr ||
                   next[0] || data[0]!=0xff || batch[0]!=0x87) return 17;
                signalled=1;
                if(WaitForSingleObject(*event_ptr,0) || status_calls || link.in65!=&fresh)return 18;
            } else if(quarantines || status_calls!=(mode!=NO_HANDLE)) return 15;
        }
    }
    return bad ? 16 : 0;
}
