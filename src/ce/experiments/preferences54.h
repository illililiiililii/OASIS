/* Portable settings record. No credentials, paths, phone IDs, calibration,
 * transient modes or register values. No I/O or automatic activation. */
#ifndef OASIS_PREFERENCES54_H
#define OASIS_PREFERENCES54_H
#include <stdint.h>
#include <stddef.h>
typedef struct {
    uint8_t home, on_attach, on_boot, usb_audio;
    uint8_t reverse_mode, attenuation, privacy;
#ifdef OASIS_SETTINGS63
    uint8_t footer; /* zero = absent in v1, one = My Menu, two = map volume */
#endif
} Preferences54;
enum { PREF54_BYTES=24 };

static inline int valid54(const Preferences54 *p)
{
#ifdef OASIS_SETTINGS63
    if (p->footer && (p->footer>2 || !p->attenuation)) return 0;
#endif
    return (p->home|p->on_attach|p->on_boot|p->usb_audio|p->privacy)<=1 &&
           p->reverse_mode<=2 && p->attenuation<=100;
}

/* IEEE CRC-32 for torn writes only. User review required on every import. */
static inline uint32_t crc54(const uint8_t *b)
{
    uint32_t v=UINT32_MAX;
    for(unsigned i=0;i<PREF54_BYTES-4;++i) {
        v^=b[i];
        for(unsigned j=0;j<8;++j) v=(v>>1)^(0xedb88320U & (0U-(v&1U)));
    }
    return ~v;
}

static inline int export54(const Preferences54 *p,uint8_t *b,size_t n)
{
    if (!p || !b || n!=PREF54_BYTES || !valid54(p)) return 0;
    const uint8_t bytes[PREF54_BYTES-4]={
        'O','A','S','I','S','G','D','1','3',1,PREF54_BYTES,
        p->home,p->on_attach,p->on_boot,p->usb_audio,p->reverse_mode,
        p->attenuation,p->privacy,0,0};
    for(unsigned i=0;i<sizeof bytes;++i)b[i]=bytes[i];
#ifdef OASIS_SETTINGS63
    if(p->footer){b[9]=2;b[18]=p->footer;}
#endif
    uint32_t crc=crc54(b);
    for(unsigned i=0;i<4;++i)b[20+i]=(uint8_t)(crc>>(8*i));
    return 1;
}

static inline int preview54(const uint8_t *b,size_t n,Preferences54 *preview)
{
    if (!b || n!=PREF54_BYTES || !preview) return 0;
    Preferences54 candidate={b[11],b[12],b[13],b[14],b[15],b[16],b[17],
#ifdef OASIS_SETTINGS63
        b[18],
#endif
    };
    uint8_t canonical[PREF54_BYTES];
    if (!export54(&candidate,canonical,sizeof canonical))return 0;
    for(unsigned i=0;i<n;++i)if(b[i]!=canonical[i])return 0;
    *preview=candidate;
    return 1;
}
#endif
