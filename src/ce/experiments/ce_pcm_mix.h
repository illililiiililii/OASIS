/* Isolated 20 ms PCM renderer. No channel advertisement or device ownership.
 * The caller owns timing and commits state only after WaveOut accepts a block. */
#ifndef I30_PCM_MIX_H
#define I30_PCM_MIX_H
#include <stdint.h>

typedef struct {
    unsigned hold_ms;
    int attenuation;  /* 0..960, 960 = music at one quarter */
} I30MixState;

static int16_t mix_clip(int sample)
{
    return sample > 32767 ? 32767 : sample < -32768 ? -32768 : (int16_t)sample;
}

/* One stereo 48 kHz input and two independent mono 16 kHz inputs. A null
 * input represents silence. Linear interpolation uses the last sample at
 * each block boundary. All pointers must be aligned PCM16 buffers. */
static int mix_voice(const int16_t *input, unsigned i, int phase)
{
    if (!input)
        return 0;
    int a = input[i], b = input[i < 319 ? i + 1 : i];
    return a + (b - a) * phase / 3;
}

static I30MixState mix_render(I30MixState state, const int16_t *music,
                              const int16_t *guidance, const int16_t *system,
                              int16_t *out)
{
    if (guidance)
        state.hold_ms = 500;
    int duck = state.hold_ms != 0;
    for (unsigned i = 0; i < 320; ++i) {
        for (int phase = 0; phase < 3; ++phase) {
            int speech = mix_voice(guidance, i, phase) + mix_voice(system, i, phase);
            if (duck && state.attenuation < 960)
                ++state.attenuation;
            if (!duck && state.attenuation > 0)
                --state.attenuation;
            int gain = 1280 - state.attenuation;
            for (int c = 0; c < 2; ++c) {
                int sample = music ? *music++ : 0;
                *out++ = mix_clip(sample * gain / 1280 + speech);
            }
        }
    }
    if (!guidance && state.hold_ms)
        state.hold_ms -= 20;
    return state;
}
#endif
