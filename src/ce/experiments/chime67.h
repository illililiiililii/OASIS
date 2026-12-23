/* Original two-phrase cues. Reuse the 66 PCM allocation and master gain.
 * Each row is a pair of triads followed by a four-note pickup and resolution. */
static inline void render66(int16_t *pcm,unsigned prefs,unsigned goodbye)
{
    static const uint16_t score[4][10]={
        {196,294,370, 262,330,392, 587,740,784,988},
        {220,330,392, 131,196,330, 880,784,587,523},
        {147,220,330, 165,247,392, 494,659,587,784},
        {196,247,370, 147,220,330, 740,494,440,294}
    };
    const unsigned theme=(prefs>>3)&1;
    const uint16_t *hz=score[theme*2+!!goodbye];
    const int gain=1+((prefs>>4)&3);
    for(unsigned i=0;i<2*C66_FRAMES;i++)pcm[i]=0;
    for(unsigned n=0;n<10;n++){
        unsigned at=n<6 ? (n/3)*14400+(n%3)*320 : (n-6)*4800;
        unsigned end=n<3 ? 15600 : (n<6 || n==9 ? C66_FRAMES : at+8640);
        unsigned attack=n<6 ? 1440 : 432;
        unsigned rise=16777216U/attack,fall=16777216U/(end-at-attack);
        unsigned step=hz[n]*0x40000U/750U,phase=0;
        for(unsigned i=at;i<end;i++,phase+=step){
            unsigned age=i-at;
            int env=(int)((age<attack ? age*rise : (end-1-i)*fall)>>8);
            int voice=note66(phase);
            if(n>=6)voice+=note66(phase*(theme?3U:2U))/8;
            int sample=(voice*env)>>16;
            int value=pcm[2*i]+(n<6 ? (sample*51)>>8 : sample>>1);
            pcm[2*i]=pcm[2*i+1]=(int16_t)value;
        }
    }
    for(unsigned i=0;i<C66_FRAMES;i++)
        pcm[i*2]=pcm[i*2+1]=(int16_t)(pcm[i*2]*gain/4);
}