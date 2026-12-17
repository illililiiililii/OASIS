#include "../src/ce/experiments/ce_guidance_services.h"

int exercise(void)
{
    uint8_t out[40];
    for (unsigned i = 0; i < sizeof(out); ++i) out[i] = 0xa5;
    if (i30_trial_audio_services(0, sizeof(out)) ||
        i30_trial_audio_services(out, 37) || out[0] != 0xa5 || out[37] != 0xa5)
        return 1;
    if (i30_trial_audio_services(out, sizeof(out)) != 38 || out[38] != 0xa5 ||
        out[3] != 6 || out[9] != 1 || out[22] != 7 || out[28] != 2)
        return 2;
    return 0;
}
