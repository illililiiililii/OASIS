/* Ephemeral display only. sample is a Home AV report, never a tuning request. */
/* Only in the private 32-bit history word. No shared AV bits or PE space added.
 * AM 500..1800, FM1 8750..10800, FM2 10801..12851. */
enum { STATION87_CAPACITY=16, FM87_SPAN=10800-8750+1 };
_Static_assert(((HOME_AV_SOURCE_MASK|HOME_AV_STATUS_MASK|HOME_AV_CAN_OPEN|
        HOME_AV_CAN_SEEK|HOME_AV_MUTED|RADIO63|SEEN63)&0xff01f800U)==0,"snapshot bit collision");
static unsigned pack_tuner87(unsigned sample)
{
    if(!valid_radio(sample))return 0;
    unsigned id=(sample&65535U)+(((sample>>16)&255U)==0x82 ? FM87_SPAN : 0);
    return (id<<24)|((id>>8)<<11);
}
static int station87(unsigned av,CE_WCHAR *text)
{
    const unsigned id=(av>>24)|(((av>>11)&63U)<<8);
    const unsigned band=id<=1800 ? 0x71 : id<=10800 ? 0x81 : 0x82;
    const unsigned frequency=band==0x82 ? id-FM87_SPAN : id;
    text[0]=0;
    if(!(av&RADIO63) || !valid_radio((band<<16)|frequency))return 0;
    const int fm=band!=0x71;
    unsigned n=0,whole=fm ? frequency/100U : frequency;
    text[n++]=fm ? L'F' : L'A';
    text[n++]=L'M';
    if(fm)text[n++]=band==0x81 ? L'1' : L'2';
    text[n++]=L' ';
    if(whole>=1000U)text[n++]=L'0'+whole/1000U;
    if(whole>=100U)text[n++]=L'0'+whole/100U%10U;
    text[n++]=L'0'+whole/10U%10U;
    text[n++]=L'0'+whole%10U;
    if(fm){
        text[n++]=L'.';
        text[n++]=L'0'+frequency/10U%10U;
        if(frequency%10U)text[n++]=L'0'+frequency%10U;
    }
    text[n++]=L' ';
    text[n++]=fm ? L'M' : L'k';
    text[n++]=L'H';
    text[n++]=L'z';
    text[n]=0;
    return 1;
}
