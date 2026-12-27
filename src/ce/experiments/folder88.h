/* Offline PC45. Only a complete player-supplied CE media path is split.
 * No directory enumeration, player calls, persisted paths or extra shared fields. */
static CE_WCHAR *usb_caption88(CE_WCHAR *caption, CE_WCHAR **folder)
{
    *folder=0;
    if(caption[0]!=L'\\')return caption;
    unsigned parent=0, leaf=1, n=1;
    for(;n<HOME_AV_TITLE_CAPACITY-1 && caption[n];++n) {
        const CE_WCHAR c=caption[n];
        if(c==L'\\') {
            if(n==leaf || caption[n-1]==L'.')return caption;
            parent=leaf;
            leaf=n+1;
        } else if(c<32 || c==L'/' || c==L':')return caption;
    }
    /* At capacity the suffix could be the middle of a longer path. */
    if(n>=HOME_AV_TITLE_CAPACITY-1 || !parent || n<=leaf+4 || caption[n-4]!=L'.')
        return caption;
    if((caption[n-3]|caption[n-2]|caption[n-1])>127)return caption;
    const unsigned ext=((caption[n-3]|32U)<<16)|((caption[n-2]|32U)<<8)|(caption[n-1]|32U);
    if(ext!=0x6d7033U && ext!=0x776d61U && ext!=0x776176U && ext!=0x6d3461U &&
       ext!=0x616163U && ext!=0x6f6767U)return caption;
    if(parent>1) {
        caption[leaf-1]=0;
        *folder=caption+parent;
    }
    return caption+leaf;
}
