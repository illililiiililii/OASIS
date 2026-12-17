/* Isolated research helper: no AAP channels, WaveOut, or device ownership.
 * Caller owns non-overlapping input/output buffers and the entire state.
 * Input is mono S16LE at 16 kHz; output is interleaved stereo S16LE at 48 kHz.
 * The first source sample is repeated three times. Later source samples emit
 * (2*previous+current)/3, (previous+2*current)/3, then current. Division is
 * signed integer truncation toward zero. This causal interpolation delays
 * transitions by up to one source frame and needs no future packet bytes.
 * Reset discards previous and partially emitted samples at STOP/session end.
 */
#ifndef I30_CE_GUIDANCE_RESAMPLE_H
#define I30_CE_GUIDANCE_RESAMPLE_H
#include <stddef.h>
#include <stdint.h>

typedef struct {
    int32_t previous, current;
    unsigned have_previous, phase; /* phase 0: idle; 1..3: pending output */
} I30GuidanceResampler;

static void i30_guidance_reset(I30GuidanceResampler *state)
{
    state->previous = state->current = 0;
    state->have_previous = state->phase = 0;
}

/* On success, consumed and produced receive byte counts. Input must end on an
 * S16 boundary; any trailing output space under 4 bytes is left untouched.
 * With valid, distinct count pointers, invalid arguments/state return -1 with
 * zero counts and no state change. All pointer arguments must be disjoint.
 */
static int i30_guidance_convert(I30GuidanceResampler *state,
                                const uint8_t *input, size_t input_size,
                                uint8_t *output, size_t output_capacity,
                                size_t *consumed, size_t *produced)
{
    size_t in = 0, out = 0;
    if (!consumed || !produced || consumed == produced)
        return -1;
    *consumed = *produced = 0;
    if (!state || (input_size && !input) || (output_capacity && !output) ||
        (input_size & 1U) || state->have_previous > 1U || state->phase > 3U ||
        state->previous < -32768 || state->previous > 32767 ||
        state->current < -32768 || state->current > 32767 ||
        (state->phase && !state->have_previous))
        return -1;
    while (output_capacity - out >= 4U) {
        int32_t value;
        uint16_t encoded;
        if (!state->phase) {
            uint32_t raw;
            if (input_size - in < 2U)
                break;
            raw = (uint32_t)input[in] | ((uint32_t)input[in + 1U] << 8);
            state->current = raw < 0x8000U ? (int32_t)raw : (int32_t)raw - 65536;
            in += 2U;
            if (!state->have_previous) {
                state->previous = state->current;
                state->have_previous = 1U;
            }
            state->phase = 1U;
        }
        value = (state->previous * (int32_t)(3U - state->phase) +
                 state->current * (int32_t)state->phase) / 3;
        encoded = (uint16_t)value;
        output[out] = output[out + 2U] = (uint8_t)encoded;
        output[out + 1U] = output[out + 3U] = (uint8_t)(encoded >> 8);
        out += 4U;
        if (state->phase == 3U) {
            state->previous = state->current;
            state->phase = 0U;
        } else {
            ++state->phase;
        }
    }
    *consumed = in;
    *produced = out;
    return 0;
}
#endif
