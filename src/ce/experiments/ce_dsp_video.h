#ifndef I30_CE_DSP_VIDEO_H
#define I30_CE_DSP_VIDEO_H

#if defined(I30_DEVICE_BUILD) && (defined(I30_VID1_STREAM23) || defined(I30_VID1_SYNTHETIC_TEST) || \
    defined(I30_VID1_KNOWN_STREAM) || defined(I30_VID1_STOCK_STREAM) || defined(I30_VID1_PHONE_REPLAY))
#error PC VID1 fixtures cannot be used in a device image
#endif

#include "../ce_aa_video_frame.h"
#include <stdint.h>

typedef struct I30DspVideo I30DspVideo;
typedef int (*I30DspSoftwareDecode)(void *context, uint8_t *bytes, unsigned size, int display);
typedef int (*I30DspPresentUyvy)(void *context, const I30VideoGeometry *geometry, const uint8_t *uyvy);

I30DspVideo *i30_dsp_video_open(void);
#ifdef I30_FIELD_DIAGNOSTICS
struct I30FieldDiag;
void i30_dsp_video_measure(I30DspVideo *video, struct I30FieldDiag *diag);
#endif
void i30_dsp_video_close(I30DspVideo *video);
int i30_dsp_video_push(I30DspVideo *video, uint8_t *bytes, unsigned size, void *context,
                       I30DspSoftwareDecode software, I30DspPresentUyvy present);

#endif
