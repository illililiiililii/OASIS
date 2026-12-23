/* Original preview tones, no OEM sample. PCM 48 kHz stereo, fixed 600 ms.
 * Preferences 0 welcome, 1 goodbye, 2 allow software wait, 3 theme,
 * 4..5 level. Neither events nor temporary output state are persisted. */
#ifndef OASIS_CHIME66_H
#define OASIS_CHIME66_H
#include <stdint.h>
#ifdef OASIS_PAIR70
enum { C66_FRAMES=192000, C66_DURATION=4000, C66_MASK=63 };
#else
enum { C66_FRAMES=28800, C66_DURATION=600, C66_MASK=63 };
#endif

static inline int tap66(uint32_t *then, uint8_t *taps, uint32_t now, int valid)
{
    if(!valid || (uint32_t)(now-*then)>2400U) *taps=0;
    if(!valid) return 0;
    *then=now;
    if(++*taps<7) return 0;
    *taps=0;
    return 1;
}

/* Only the PC test feeds validated edge events. Duplicate wakeups are
 * not new ignition cycles. A denied cue is never replayed later. */
typedef struct { unsigned cycle,seen; } Cycle66;
static inline unsigned cue66(Cycle66 *s,unsigned cycle,unsigned goodbye,
                             unsigned prefs,int allowed,unsigned *wait)
{
    *wait=0;
    if(!cycle || goodbye>1 || prefs>C66_MASK) return 0;
    if(!goodbye && cycle>s->cycle){s->cycle=cycle;s->seen=0;}
    if(cycle!=s->cycle || (s->seen&(1u<<goodbye)) || (goodbye && !s->seen))return 0;
    s->seen|=1u<<goodbye;
    if(!allowed || !(prefs&(1u<<goodbye)))return 0;
    if(goodbye && (prefs&4)) *wait=C66_DURATION;
    return 1;
}

static inline int note66(uint32_t phase)
{
    unsigned p=(phase>>16)&255;
    int x=(int)(p&127);
    int y=x*(128-x);
    return p<128 ? y : -y;
}

#ifdef OASIS_PAIR70
/* PC preview only. Pinned mono PCM is scaled offline to the preview ceiling. */
extern const int16_t pair70[4][C66_FRAMES];
static inline void render66(int16_t *pcm,unsigned prefs,unsigned goodbye)
{
    const int16_t *src=pair70[((prefs>>2)&2) | !!goodbye];
    int gain=1+((prefs>>4)&3);
    for(unsigned i=0;i<C66_FRAMES;i++){
        int16_t s=(int16_t)((src[i]*gain)/4);
        pcm[2*i]=pcm[2*i+1]=s;
    }
}
#elif defined(OASIS_SCORE67)
#include "chime67.h"
#else
static inline void render66(int16_t *pcm,unsigned prefs,unsigned goodbye)
{
    static const uint16_t pitch[2][3]={{523,659,784},{440,554,831}};
    unsigned level=1+((prefs>>4)&3);
    for(unsigned i=0;i<C66_FRAMES;i++){
        int sum=0;
        for(unsigned j=0;j<3;j++){
            unsigned t=i-j*6720;
            if(t>=15360)continue;
            unsigned hz=pitch[(prefs>>3)&1][goodbye ? 2-j : j];
            uint32_t phase=t*((hz*0x40000U)/750U);
            int env=t<960 ? (int)t*15 : 15360-(int)t;
            int sample=note66(phase);
            if(prefs&8)sample+=note66(phase*2)/5;
            sum+=sample*env/15360;
        }
        pcm[2*i]=pcm[2*i+1]=(int16_t)(sum*(int)level/6);
    }
}
#endif
#endif
