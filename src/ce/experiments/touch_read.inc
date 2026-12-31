/* Included after touch_window and reset_pointer for the matched PC build.
 * Count reports, not window calls, against the ordinary four-sample limit. */
#include "touch_pair.h"
static int read_moves(Projection *video, unsigned slot, uint32_t *sample, uint32_t *pending)
{
    if (*pending) {
        *sample=*pending;
        *pending=0;
        return 1;
    }
    if (!video->pointer_down || slot>=3)
        return touch_window(video,I30_TOUCH_READ,sample);
    if (!SendMessageTimeout(video->window,I30_TOUCH_MESSAGE,I30_TOUCH_READ,
                            MOVE_PAIR_REQUEST,0,100,sample))
        return 0;
    if ((*sample&MOVE_PAIR_TAG) && !unpack_moves(*sample,sample,pending))
        *sample=I30_TOUCH_RESET;
    return 1;
}
