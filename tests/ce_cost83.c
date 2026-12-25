/* Same mocked HCD for both builds. No packet synthesis inside the measured read. */
#define exercise original_notify_checks
#include "ce_notify65.c"
#undef exercise

static CE_HANDLE deliver(CE_HANDLE pipe, UsbNotify notify, void *arg, uint32_t flags,
                         uint32_t bytes, void *buf, uint32_t phy)
{
    if (buf!=batch || arg!=&in.event || bytes!=512 || signalled) return 0;
    ++submissions;
    signalled=1;
    return (CE_HANDLE)4;
}

int exercise(unsigned prefix)
{
    static const UsbFunctions api={.complete=ready,.status=status,
                                   .close_transfer=release,.bulk_transfer=deliver};
    in.event=(CE_HANDLE)1;
    UsbLink link={.api=&api,.in65=&in,.out65=&out,.stage=USB_STAGE_VIDEO,
                  .batch=batch,.stop=(CE_HANDLE)3,.read_size=512,.timeout=20,.poll=poll};
    if(!prefix || prefix>512) return 1;
    length=512;
    for(unsigned j=0;j<512;j++)batch[j]=(uint8_t)(j+1);
    for(unsigned i=0;i<64;i++) {
        if(read_link(&link,data,prefix)!=(int)prefix)return 2;
        if(prefix<512 && read_link(&link,data+prefix,512-prefix)!=(int)(512-prefix))return 3;
        if(link.offset!=link.used || link.next_in || submissions!=i+1 || closes!=submissions)return 4;
    }
    for(unsigned j=0;j<512;j++)if(data[j]!=(uint8_t)(j+1))return 5;
    return bad || quarantines || polls || status_calls!=64;
}
