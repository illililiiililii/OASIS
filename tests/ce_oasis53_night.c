/* Actual projection sensor subscription/encoding. No guest, phone or MICOM. */
#define I30_PROJECTION_NIGHT_SENSOR 1
#define exercise original_exercise
#include "ce_audio_preemption.c"
#undef exercise

static int lamp = -1, hour = 12;
static unsigned emitted, value, opened, started, reject_event;

void GetLocalTime(CeLocalTime *t) { t->hour = (uint16_t)hour; }
int oasis53_illumination(void) { return lamp; }

static int sensor53(void *ctx, unsigned channel, unsigned flags, const uint8_t *m, unsigned n)
{
    (void)ctx;
    if (channel != SENSOR_CHANNEL) return 0;
    if (flags == CONTROL && n == 4 && m[1] == 8) { ++opened; return 1; }
    if (flags || n < 4 || m[0] != 128) return 0;
    if (m[1] == 2 && m[2] == 8 && !m[3]) { ++started; return 1; }
    if (n != 6 || m[1] != 3 || m[2] != 0x52 || m[3] != 2 || m[4] != 8 || m[5] > 1)
        return 0;
    if (reject_event) return 0;
    value = m[5];
    ++emitted;
    return 1;
}

int exercise(void)
{
    const I30SecureChannel wire = {.send=sensor53};
    Projection v = {.wire=&wire};
    uint8_t open[] = {0,7,8,1,16,SENSOR_CHANNEL}, start[] = {128,1,8,10};
    now = 0xffffff00U;
    if (sensor_message(&v,0,SENSOR_START,start,sizeof(start))) return 1;
    if (!sensor_message(&v,CONTROL,OPEN,open,sizeof(open)) || opened!=1) return 2;
    if (!sensor_message(&v,0,SENSOR_START,start,sizeof(start)) || !v.sensor_subscribed ||
        started!=1 || emitted!=1 || value) return 3;
    lamp=1;
    now+=999;
    if (!sample_night_mode(&v,0) || emitted!=1) return 4;
    ++now;
    if (!sample_night_mode(&v,0)) return 5;
#ifdef OASIS_ILLUMINATION53
    if (emitted!=2 || !value) return 6;
#else
    if (emitted!=1 || value) return 7;
#endif
    now+=1000;
    unsigned prior=emitted;
    if (!sample_night_mode(&v,0) || prior!=emitted) return 8;
    lamp=0; hour=21; now+=1000;
    if (!sample_night_mode(&v,0)) return 9;
#ifdef OASIS_ILLUMINATION53
    if (emitted!=3 || value) return 10;
#else
    if (emitted!=2 || !value) return 11;
#endif
    lamp=-1; now+=1000;
    if (!sample_night_mode(&v,0) || !value) return 12;
    lamp=2; hour=6; now+=1000;
    if (!sample_night_mode(&v,0) || value) return 13;
    /* Do not remember a transition that the secure channel refused. */
    prior=emitted;
    lamp=1; hour=20; now+=1000; reject_event=1;
    if (sample_night_mode(&v,0) || v.night_mode || emitted!=prior) return 15;
    reject_event=0; now+=1000;
    if (!sample_night_mode(&v,0) || !v.night_mode || !value || emitted!=prior+1) return 16;
    if (!sensor_message(&v,CONTROL,CLOSE,0,0) || v.sensor_open || v.sensor_subscribed) return 14;

    /* An accepted start reply and a refused first value are distinct. */
    if (!sensor_message(&v,CONTROL,OPEN,open,sizeof(open)) || opened!=2) return 17;
    prior=emitted; reject_event=1; lamp=0; hour=10;
    if (sensor_message(&v,0,SENSOR_START,start,sizeof(start)) || v.sensor_subscribed ||
        !v.night_mode || emitted!=prior || started!=2) return 18;
    if (!sensor_message(&v,CONTROL,CLOSE,0,0) || v.sensor_open || v.sensor_subscribed) return 19;
    reject_event=0;
    if (!sensor_message(&v,CONTROL,OPEN,open,sizeof(open)) || opened!=3) return 20;
    if (!sensor_message(&v,0,SENSOR_START,start,sizeof(start)) || !v.sensor_subscribed ||
        v.night_mode || value || emitted!=prior+1 || started!=3) return 21;
    if (!sensor_message(&v,CONTROL,CLOSE,0,0) || v.sensor_open || v.sensor_subscribed) return 22;
    return 0;
}
