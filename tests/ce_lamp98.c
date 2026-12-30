/* Replay previously verified .061 reader outputs to an in-memory AA sink. */
#define OASIS_ILLUMINATION53 1
#define I30_PROJECTION_NIGHT_SENSOR 1
#define exercise original_exercise
#include "ce_audio_preemption.c"
#undef exercise
#include "../src/ce/experiments/illumination98.h"

static OasisLamp98 observation;
static uint32_t epoch=7, lifetime=2000;
static int hour=21;
static unsigned count, last;
void GetLocalTime(CeLocalTime *t) { t->hour=(uint16_t)hour; }
int oasis53_illumination(void) { return oasis_lamp98(observation,epoch,now,lifetime); }

static int sink(void *ctx,unsigned channel,unsigned flags,const uint8_t *p,unsigned bytes)
{
    (void)ctx;
    if (channel!=SENSOR_CHANNEL) return 0;
    if (flags==CONTROL && bytes==4 && p[1]==8) return 1;
    if (flags || bytes<4 || p[0]!=128) return 0;
    if (bytes==4 && p[1]==2 && p[2]==8 && !p[3]) return 1;
    if (bytes!=6 || p[1]!=3 || p[2]!=0x52 || p[3]!=2 || p[4]!=8 || p[5]>1) return 0;
    last=p[5];
    ++count;
    return 1;
}

int exercise(void)
{
    const I30SecureChannel wire={.send=sink};
    Projection v={.wire=&wire};
    uint8_t open[]={0,7,8,1,16,SENSOR_CHANNEL},start[]={128,1,8,10};
    const unsigned values[]=AV_OBSERVED98;
    now=0xfffffa00U;
    if (!sensor_message(&v,CONTROL,OPEN,open,sizeof(open)) ||
        !sensor_message(&v,0,SENSOR_START,start,sizeof(start))) return 1;
    if (oasis53_illumination()!=-1 || count!=1 || !last) return 2;
    for (unsigned i=0;i<sizeof(values)/sizeof(values[0]);++i) {
        now+=1000U;
        unsigned prior=count, was=last;
        observation=(OasisLamp98){epoch,now,1,(int)values[i]};
        if (!sample_night_mode(&v,0) || last!=values[i] ||
            count!=prior+(was!=values[i])) return 3;
    }
    if (last || count!=4) return 4;
    now+=1000;
    if (!sample_night_mode(&v,0) || last || count!=4) return 5;
    now+=1000;
    if (oasis53_illumination()!=-1 || !sample_night_mode(&v,0) || !last || count!=5) return 6;
    observation.observed_ms=now;
    ++epoch;
    if (oasis53_illumination()!=-1) return 7;
    observation.owner=epoch;
    if (oasis53_illumination()!=0) return 8;
    observation.observed_ms=now+1;
    if (oasis53_illumination()!=-1) return 9;
    observation.observed_ms=0xfffffffeU; now=1;
    if (oasis53_illumination()!=0) return 10;
    observation.received=0;
    if (oasis53_illumination()!=-1) return 11;
    observation.received=1; observation.illuminate=2;
    if (oasis53_illumination()!=-1) return 12;
    observation.illuminate=1; lifetime=0;
    if (oasis53_illumination()!=-1) return 13;
    lifetime=0x80000000U;
    if (oasis53_illumination()!=-1) return 14;
    if (!sensor_message(&v,CONTROL,CLOSE,0,0) || v.sensor_open || v.sensor_subscribed) return 15;
    return 0;
}
