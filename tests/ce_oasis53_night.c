/* Actual projection sensor subscription/encoding. No guest, phone or MICOM. */
#define I30_PROJECTION_NIGHT_SENSOR 1
#define exercise original_exercise
#include "ce_audio_preemption.c"
#undef exercise

static int lamp = -1, hour = 12;
static unsigned emitted, value, opened, started;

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
    if (!sensor_message(&v,CONTROL,CLOSE,0,0) || v.sensor_open || v.sensor_subscribed) return 14;
    return 0;
}
