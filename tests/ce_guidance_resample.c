#include "../src/ce/experiments/ce_guidance_resample.h"

static const uint8_t input[] = {
    0xb8, 0x0b, 0x48, 0xf4, 0xff, 0x7f, 0x00, 0x80, 0xfe, 0xff, 0x00, 0x00
};
static const int32_t golden[] = {
    3000,3000,3000, 1000,-1000,-3000, 8922,20844,32767,
    10922,-10923,-32768, -21846,-10924,-2, -1,0,0
};
static uint8_t full[72], split[72], reset_out[12];

static int32_t sample(const uint8_t *p)
{
    uint32_t value = (uint32_t)p[0] | ((uint32_t)p[1] << 8);
    return value < 0x8000U ? (int32_t)value : (int32_t)value - 65536;
}

int exercise(void)
{
    I30GuidanceResampler state;
    size_t in, out, input_pos = 0, output_pos = 0;
    unsigned loops = 0;
    i30_guidance_reset(&state);
    if (i30_guidance_convert(&state, input, sizeof(input), full, sizeof(full), &in, &out) ||
        in != sizeof(input) || out != sizeof(full) || state.phase)
        return 1;
    for (unsigned i = 0; i < 18U; ++i)
        if (sample(full + 4U*i) != golden[i] || sample(full + 4U*i + 2U) != golden[i])
            return 2;
    i30_guidance_reset(&state);
    while ((input_pos < sizeof(input) || state.phase) && loops < 100U) {
        static const unsigned capacities[] = {0, 3, 4, 5, 8, 12};
        size_t cap = capacities[loops++ % 6U];
        size_t chunk = input_pos < sizeof(input) ? 2U : 0U;
        if (cap > sizeof(split) - output_pos)
            cap = sizeof(split) - output_pos;
        if (i30_guidance_convert(&state, input + input_pos, chunk, split + output_pos, cap, &in, &out) ||
            in > chunk || (in & 1U) || out > cap || (out & 3U))
            return 3;
        input_pos += in;
        output_pos += out;
    }
    if (input_pos != sizeof(input) || output_pos != sizeof(split) || state.phase)
        return 4;
    for (unsigned i = 0; i < sizeof(full); ++i)
        if (full[i] != split[i])
            return 5;
    /* Stop after one of three outputs: reset must discard both held samples. */
    i30_guidance_reset(&state);
    if (i30_guidance_convert(&state, input, 2, reset_out, 4, &in, &out) || in != 2 || out != 4 || state.phase != 2)
        return 6;
    i30_guidance_reset(&state);
    if (i30_guidance_convert(&state, input + 8, 2, reset_out, sizeof(reset_out), &in, &out) || in != 2 || out != 12)
        return 7;
    for (unsigned i = 0; i < 3; ++i)
        if (sample(reset_out + 4*i) != -2 || sample(reset_out + 4*i + 2) != -2)
            return 8;
    /* Incomplete source and invalid state must not mutate valid state. */
    if (i30_guidance_convert(&state, input, 1, reset_out, sizeof(reset_out), &in, &out) != -1 ||
        in || out || state.previous != -2 || state.phase)
        return 9;
    state.phase = 4;
    if (i30_guidance_convert(&state, input, 2, reset_out, sizeof(reset_out), &in, &out) != -1 ||
        in || out || state.phase != 4)
        return 10;
    return 0;
}
