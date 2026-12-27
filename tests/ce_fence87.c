/* PC ARM fixture. Failed notified IN must not quietly become a new polled IN. */
#define exercise checks65
#include "ce_notify65.c"
#undef exercise

static uint8_t scratch[512];
static unsigned allocations;
CE_HANDLE LocalAlloc(uint32_t flags,uint32_t bytes)
{
    ++allocations;
    return scratch;
}
CE_HANDLE LocalFree(CE_HANDLE ptr) { ++bad; return 0; }

int exercise(void)
{
    static const UsbFunctions api={.complete=ready,.status=status,
                                   .close_transfer=release,.bulk_transfer=bulk};
    static const enum Mode cases[]={POLL_STOP,FAILED_WAIT,NO_SIGNAL,FAILED_CLOSE,EARLY,DRIVER_ERROR};
    for (unsigned i=0;i<sizeof(cases)/sizeof(*cases);i++){
        in.event=(CE_HANDLE)1;
        out.event=(CE_HANDLE)2;
        UsbLink link={.api=&api,.in65=&in,.out65=&out,.stage=USB_STAGE_VIDEO,
                      .batch=batch,.stop=(CE_HANDLE)3,.read_size=512,.timeout=20,.poll=poll};
        elapsed=waits=status_calls=closes=polls=submissions=signalled=completed=quarantines=0;
        allocations=0;
        mode=cases[i];
        data[0]=0xfe;
        length=4;
        int n=read_link(&link,data,4);
        if (bad || allocations || submissions!=1 || closes!=1 || link.out65!=&out) return 1;
        if (mode==EARLY || mode==DRIVER_ERROR) {
            if (link.retained86 || link.in65!=&in || !link.batch ||
                (mode==EARLY ? n!=4 : n!=-1))return 2;
            continue;
        }
        if (n!=-1 || data[0]!=0xfe || dma!=batch || event_ptr!=&in.event) return 3;
        /* Simulate error-cleanup on the same connection, not a new session. */
        elapsed=0;
        mode=EARLY;
        unsigned count=submissions;
        if(read_link(&link,data,4)!=-1 || count!=submissions || allocations) return 4;
        if (read_pcm(&link,data,4)!=-1 || count!=submissions || allocations) return 5;
        if(!link.retained86 || link.batch || link.in65 || link.next_in || transfer_allowed(&link))return 6;
        ((uint8_t*)dma)[0]=0x7e;
        if (*event_ptr!=(CE_HANDLE)1 || data[0]!=0xfe || out.event!=(CE_HANDLE)2) return 7;
    }
    /* A write that fails while polling IN must close the IN too.
     * The final callback can still prove its own retirement, not IO success. */
    for(unsigned seen=0;seen<2;++seen) {
        UsbLink link={.api=&api,.in65=&in,.out65=&out,.stage=USB_STAGE_VIDEO,
                      .batch=batch,.stop=(CE_HANDLE)3,.read_size=512,.timeout=20};
        elapsed=closes=status_calls=signalled=0;
        in.event=out.event=(CE_HANDLE)1; /* one active mock signal at a time */
        mode=NO_SIGNAL;
        if(finish(&link,(CE_HANDLE)5,4,0,USB_TRANSFER_BULK_OUT)!=-1 ||
           !link.retained86 || link.out_retired70 || closes!=1)return 8;
        elapsed=0;
        signalled=seen;
        if(finish(&link,(CE_HANDLE)4,4,1,USB_TRANSFER_BULK_IN)!=-1 ||
           closes!=2 || status_calls || signalled || !link.retained86 ||
           (!!link.batch)!=seen || (!!link.in65)!=seen)return 9;
    }
    return bad ? 10 : 0;
}
