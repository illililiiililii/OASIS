#ifndef I30_CE_AA_VIDEO_H
#define I30_CE_AA_VIDEO_H

#include "ce_minimal.h"
#include "ce_aa_acceleration.h"
#include "ce_aa_video_frame.h"

enum { I30_VIDEO_INPUT_LIMIT = 2 * 1024 * 1024 };
#ifdef OASIS_DEV49
enum { I30_SCALAR_PACKET_LIMIT = 512 * 1024 };
#endif

typedef struct I30Video I30Video;

typedef struct I30VideoTarget {
    void *context;
    CE_HANDLE (*begin)(void *context);
    void (*end)(void *context, CE_HANDLE dc);
#ifdef I30_VIDEO_UYVY_STAGING
    /* Synchronous consumers return 1 when shown, 0 to try GDI, or -1 if
     * ownership was revoked. Never retain the decoder's input. */
    int (*present_yuv)(void *context, const I30VideoGeometry *geometry, const uint8_t *i420);
#ifdef I30_CE_DSP_VIDEO
    int (*present_uyvy)(void *context, const I30VideoGeometry *geometry, const uint8_t *uyvy);
#endif
#endif
#if defined(OASIS_DEV47) || (defined(I30_DEVICE_BUILD) && defined(I30_VIDEO_WORKER))
#define I30_WORKER_VIDEO_LEASE 1
    /* Reject an already revoked job after decode and before color conversion.
     * The DC acquisition path still checks ownership again before drawing. */
    int (*valid)(void *);
#endif
#ifdef OASIS_DEV47
    /* Synchronous packed consumer. Unset on the WinCE GDI path. */
    int (*packed47)(void *,const uint8_t *,unsigned);
#endif
} I30VideoTarget;
#ifdef OASIS_DEV47
/* Only an exclusively owned packet with at least 64 writable tail bytes. */
int i30_video_owned47(I30Video *,const I30VideoTarget *,uint8_t *,unsigned);
#endif

#ifdef I30_VIDEO_DDRAW_EXPERIMENT
struct I30UyvyOverlay;
/* Explicit per-stream opt-in. The caller owns the overlay until deselection
 * or stream close. Yield immediately from any explicit loss-of-focus event. */
void i30_video_set_overlay(I30Video *video, struct I30UyvyOverlay *overlay);
void i30_video_yield_overlay(I30Video *video);
#endif

#ifdef I30_RUNTIME_ACCELERATION
I30Video *i30_video_open_selected(enum I30Acceleration acceleration);
#else
I30Video *i30_video_open(void);
#endif
void i30_video_close(I30Video *video);
#ifdef I30_FIELD_DIAGNOSTICS
struct I30FieldDiag;
void i30_video_measure(I30Video *video, struct I30FieldDiag *diag);
#endif

/* Decode mutable Annex B data. A null target updates the decoder without presenting.
 * Return the number of pictures consumed by the target, or -1 on error. */
int i30_video_push(I30Video *video, const I30VideoTarget *target, uint8_t *bytes, unsigned size);

#endif
