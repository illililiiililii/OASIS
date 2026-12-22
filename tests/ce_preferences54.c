#include "../src/ce/experiments/preferences54.h"
int exercise(void)
{
    Preferences54 p={1,0,0,1,1,65,1}, preview={0};
    uint8_t bytes[PREF54_BYTES];
    if(!export54(&p,bytes,sizeof bytes))return 1;
    for(unsigned n=0;n<=PREF54_BYTES+1;++n)
        if(n!=PREF54_BYTES && preview54(bytes,n,&preview))return 2;
    for(unsigned i=0;i<8*PREF54_BYTES;++i) {
        bytes[i/8]^=1U<<(i%8);
        if(preview54(bytes,sizeof bytes,&preview) || preview.home || preview.privacy)return 3;
        bytes[i/8]^=1U<<(i%8);
    }
    if(!preview54(bytes,sizeof bytes,&preview) || !preview.home || preview.on_attach ||
       preview.on_boot || !preview.usb_audio || preview.reverse_mode!=1 ||
       preview.attenuation!=65 || !preview.privacy)return 4;
    p.attenuation=101;
    if(export54(&p,bytes,sizeof bytes))return 5;
    p.attenuation=0; p.privacy=2;
    if(export54(&p,bytes,sizeof bytes))return 6;
    return 0;
}
