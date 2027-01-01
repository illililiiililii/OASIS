/* Features 13/16. Serialized assessment only. A global SOUND B5
 * report has no endpoint tag, so by itself it cannot arm either path. */
#ifndef OASIS_SOUND_POSITION_H
#define OASIS_SOUND_POSITION_H
#include "sleep_select.h"
#include "call_position.h"

enum PositionSource { POSITION_UNKNOWN, POSITION_MEDIA, POSITION_HFP };
typedef struct {
    SleepChoice media;
    CallWatch call;
} PositionWatches;

typedef struct {
    enum PositionSource source;
    uint32_t session; /* zero for media, independently verified for HFP */
    SleepPosition axes;
    int user_edit;
} PositionObservation;

typedef struct {
    O53Plan plan;
    unsigned music_gain;
    enum SleepDecision media;
    enum CallReview call;
    SleepPosition pair;
} PositionDecision;

/* Never pass a call readback to a deferred media restore, even when
 * both getters return identical axes for the same Bluetooth owner.
 * Unknown manual edits invalidate both snapshots. No hardware writes. */
static inline PositionDecision position_step(PositionWatches *w,Audio54 *audio,
    O53Input in,int routing,enum SleepSelection change,uint8_t front,
    CallCalibration cal,PositionObservation report,int started,
    unsigned reduction,uint32_t now)
{
    PositionDecision d={0};
    int known=call_preference(audio,routing);
    int hfp=report.source==POSITION_HFP && cal.exclusive==1 &&
            cal.session && report.session==cal.session;
    int media=report.source==POSITION_MEDIA && !report.session;
    SleepPosition none={0},speech;
    /* Hang-up does not release the HFP position. Until the call read-back
     * completes, a coincident media report cannot authorize a restore.
     * Still process explicit edits and invalidate a changed position. */
    int held=w->call.phase!=CALL_EMPTY;
    int edit=report.user_edit && !hfp;
    SleepWatch *watch=&w->media.watch;
    if (held && media && watch->phase && report.axes.valid==1 &&
        report.axes.owner==in.owner && report.axes.stamp==now &&
        now!=watch->stamp && now-watch->stamp<0x80000000U) {
        /* Fence a repeated read in the same clock tick after call release. */
        watch->stamp=now;
        if (!sleep_expected(watch,report.axes)) edit=1;
    }
    /* sleep_step evaluates plan54 exactly once for this AV event. */
    d.media=sleep_step(&w->media,audio,in,change,media && !held ? report.axes : none,
                       edit,front,reduction,now,
                       &d.plan,&d.music_gain,&d.pair);
    d.call=call_after_plan(&w->call,audio,in,known,cal,hfp ? report.axes : none,
                           now,started,report.user_edit && !media,&d.plan,&speech);
    if (speech.valid) d.pair=speech;
    return d;
}
#endif
