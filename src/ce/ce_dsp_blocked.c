/* Device builds must never acquire VID1 until physical ownership is proven.
 * Keep the existing setting and diagnostics while dispatching to software.
 * This translation unit contains no mailbox, DMA, or PC observer protocol. */
#ifndef I30_DEVICE_BUILD
#error Device policy is only selected for device builds
#endif

#include "experiments/ce_dsp_video.h"
#include "ce_aa_field_diag.h"
#include <stdlib.h>

/* dsp_unverified v1, mirrored by gd13my_field_accel_log.py. */
enum {
    NO_OWNER_EPOCH = 1u, NO_FINAL_MAPPING = 2u, NO_INPUT_PUBLICATION = 4u,
    NO_WRITER_FENCE = 8u, NO_OUTPUT_VISIBILITY = 16u, NO_SCAN_END = 32u,
    NO_VERIFIED_UNMAP = 64u
};

struct I30DspVideo {
    int reported;
#ifdef I30_FIELD_DIAGNOSTICS
    I30FieldDiag *diag;
#endif
};

I30DspVideo *i30_dsp_video_open(void)
{
    I30DspVideo *video = malloc(sizeof(*video));
    if (video)
        *video = (I30DspVideo){0};
    return video;
}

#ifdef I30_FIELD_DIAGNOSTICS
void i30_dsp_video_measure(I30DspVideo *video, I30FieldDiag *diag)
{
    if (video->diag != diag)
        video->reported = 0;
    video->diag = diag;
}
#endif

void i30_dsp_video_close(I30DspVideo *video)
{
    free(video);
}

int i30_dsp_video_push(I30DspVideo *video, uint8_t *bytes, unsigned size, void *context,
                       I30DspSoftwareDecode software, I30DspPresentUyvy present)
{
    (void)present;
#ifdef I30_FIELD_DIAGNOSTICS
    /* Do not consume the one-shot diagnostic before a sink is attached.
     * v1 describes missing device guarantees, never measured failures. */
    if (video && video->diag && video->diag->file && !video->reported) {
        i30_field_event(video->diag, "dsp_fallback", I30_DSP_NO_FENCE, 0);
        i30_field_event(video->diag, "dsp_unverified", 1,
                        NO_OWNER_EPOCH | NO_FINAL_MAPPING | NO_INPUT_PUBLICATION |
                        NO_WRITER_FENCE | NO_OUTPUT_VISIBILITY | NO_SCAN_END |
                        NO_VERIFIED_UNMAP);
        video->reported = 1;
    }
#else
    (void)video;
#endif
    return software(context, bytes, size, 1);
}
