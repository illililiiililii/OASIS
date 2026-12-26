/* No notification slot after allocation / CreateEvent failure: poll instead. */
#define exercise notify_checks
#include "ce_notify65.c"
#undef exercise

static CE_HANDLE plain(CE_HANDLE pipe,UsbNotify cb,void *arg,uint32_t flags,
                       uint32_t n,void *buf,uint32_t phy)
{
    if (arg || cb || submissions!=closes || !(flags&USB_IN) || !buf || n!=512)
        ++bad;
    ++submissions;
    for (unsigned i=0;i<n;i++) ((uint8_t*)buf)[i]=(uint8_t)(i+submissions);
    length=n;
    return (CE_HANDLE)4;
}

int exercise(void)
{
    static const UsbFunctions api={.complete=ready,.status=status,
                                   .close_transfer=release,.bulk_transfer=plain};
    for(unsigned b=0;b<2;b++){
        UsbLink link={.api=&api,.out65=&out,.stage=USB_STAGE_VIDEO,
                      .batch=b?batch:0,.stop=(CE_HANDLE)3,.read_size=512,.timeout=20,.poll=poll};
        for (unsigned i=0;i<8;i++) {
            unsigned id=submissions+1;
            if (read_pcm(&link,data,512)!=512) return 1;
            for(unsigned j=0;j<512;j++) if(data[j]!=(uint8_t)(j+id))return 2;
            if (read_link(&link,data,4)!=4) return 3;
            if (read_link(&link,data+4,508)!=508) return 4;
            for(unsigned j=0;j<512;j++) if(data[j]!=(uint8_t)(j+id+1))return 5;
            if (bad || link.next_in || link.borrowed83 || submissions!=closes ||
                id+1!=submissions || link.offset!=link.used || link.in65) return 6;
        }
    }
    return 0;
}
