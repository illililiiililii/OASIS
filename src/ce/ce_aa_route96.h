/* Read-only session configuration. None of these flags grant focus, prove
 * A2DP delivery or confirm that the vehicle amplifier produced sound. */
#ifndef I30_ROUTE96_H
#define I30_ROUTE96_H
#define ROUTE96_BT L"OASIS.96.MusicBT"
#define ROUTE96_USB L"OASIS.96.MusicUSB"
#define ROUTE96_GUIDE L"OASIS.96.MusicBT.GuideUSB"
enum { ROUTE96_UNKNOWN, ROUTE96_STOCK, ROUTE96_CABLE, ROUTE96_SPLIT };
#ifdef OASIS_ROUTE96_PUBLISH
static const CE_WCHAR *music_path96(int playback,int usb,int guidance)
{
    if (usb) return playback && !guidance ? ROUTE96_USB : 0;
    return playback && guidance ? ROUTE96_GUIDE : ROUTE96_BT;
}
#endif
#ifdef OASIS_ROUTE96_VIEW
static unsigned read_path96(void)
{
    int a=event61(ROUTE96_BT),b=event61(ROUTE96_USB),c=event61(ROUTE96_GUIDE);
    if (a<0 || b<0 || c<0 || a+b+c!=1) return ROUTE96_UNKNOWN;
    return a ? ROUTE96_STOCK : b ? ROUTE96_CABLE : ROUTE96_SPLIT;
}
#ifdef OASIS_NEXT99
/* Compare the saved MUSIC choice with the observed session. Split guidance
 * keeps BT music. Missing/contradictory observations never imply a switch. */
static int pending99(unsigned path,int option)
{
    return option==0 ? path==ROUTE96_CABLE :
           option==1 && (path==ROUTE96_STOCK || path==ROUTE96_SPLIT);
}
static const W *preference99(unsigned path,int option)
{
    if (option!=0 && option!=1) return L"확인 필요";
    if (pending99(path,option)) return option ? L"다음 연결  USB" : L"다음 연결  Bluetooth";
    return option ? L"USB" : L"Bluetooth";
}
#endif
static const W *music_label96(unsigned path)
{
    switch (path) {
        case ROUTE96_STOCK: return L"이번 연결   순정 Bluetooth";
        case ROUTE96_CABLE: return L"이번 연결   USB 음악";
        case ROUTE96_SPLIT: return L"이번 연결   BT 음악 / USB 안내";
        default: return L"이번 연결   경로 미확인";
    }
}
#endif
#endif
