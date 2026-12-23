/* Use the .061 LibClock +0x2058 time source without changing CE or the RTC. */
typedef struct { uint16_t year,month,weekday,day,hour,minute,second,millis; } ClockTime63;
extern void GetSystemTime(ClockTime63 *);
extern const uint16_t av_clock63[];
static const CeRect clock_rect63={304,0,496,59};

static U minute63(void)
{
    ClockTime63 local;
    GetSystemTime(&local);
    return local.hour<24 && local.minute<60 ? 60U*local.hour+local.minute : 1440U;
}

static unsigned digits63(U minute, W *out)
{
    if(minute>=1440U){out[0]=0;return 0;}
    unsigned hour=minute/60U%12U, n=0;
    if(!hour)hour=12;
    if(hour>=10)out[n++]='1';
    out[n++]='0'+hour%10U;
    out[n++]=':';
    out[n++]='0'+minute%60U/10U;
    out[n++]='0'+minute%10U;
    out[n]=0;
    return minute>=720U ? 2 : 1;
}

static void paint_clock63(H dc)
{
    W text[6];
    unsigned period=digits63(settings55.minute63,text);
    if(!period)return;
    /* Bottom-up native RGB565. Decode once per paint into a short-lived DIB.
     * No bitmap handles, polling thread, file IO or shared AV object. */
    enum { WIDTH=192, HEIGHT=59, FACE=WIDTH*HEIGHT, LABEL=42*27, TOTAL=FACE+2*LABEL };
    uint16_t *pixels=LocalAlloc(0,TOTAL*2);
    if(pixels){
        unsigned used=0;
        for(const uint16_t *p=av_clock63;used<TOTAL && p[0] && p[0]<=TOTAL-used;p+=2)
            for(unsigned i=0;i<p[0];++i)pixels[used++]=p[1];
        if(used==TOTAL){
            const uint16_t *label=pixels+FACE+(period-1)*LABEL;
            for(unsigned j=0;j<27;j++)
                for(unsigned x=0;x<42;x++)
                    pixels[(15+j)*WIDTH+126+x]=label[42*j+x];
            static const U dib[]={40,WIDTH,HEIGHT,0x00100001,3,FACE*2,0,0,0,0,0xf800,0x07e0,0x001f};
            StretchDIBits(dc,304,0,WIDTH,HEIGHT,0,0,WIDTH,HEIGHT,pixels,dib,0,0x00cc0020U);
        }
        LocalFree(pixels);
    }else return;
    i30_ui_text(dc,home_state.heading,text,(CeRect){326,1,429,59},0xefdfdc,I30_UI_CENTER);
}
