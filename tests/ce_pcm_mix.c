#include "../src/ce/experiments/ce_pcm_mix.h"

static int16_t music[1920], nav[320], system_tone[320], out[1920];

int exercise(void)
{
    for (int i = 0; i < 960; ++i) {
        music[2*i] = 12000;
        music[2*i+1] = -12000;
    }
    for (int i = 0; i < 320; ++i) {
        nav[i] = 6000;
        system_tone[i] = -3000;
    }
    I30MixState state = {0};
    state = mix_render(state, music, 0, system_tone, out);
    if (out[0] != 9000 || out[1919] != -15000 || state.hold_ms)
        return 1;
    I30MixState next = mix_render(state, music, nav, system_tone, out);
    if (out[1918] != 6000 || out[1919] != 0 || next.hold_ms != 500 || state.attenuation)
        return 2;
    state = mix_render(next, music, 0, 0, out);
    if (state.hold_ms != 480 || out[1918] != 3000 || out[1919] != -3000)
        return 3;
    state = mix_render(state, music, nav, 0, out);
    if (state.hold_ms != 500 || out[1918] != 9000)
        return 4;
    for (int block = 0; block < 25; ++block) {
        state = mix_render(state, music, 0, 0, out);
        if (out[1918] != 3000 || state.hold_ms != 480 - block * 20)
            return 5;
    }
    state = mix_render(state, music, 0, 0, out);
    if (state.attenuation || out[1918] != 12000 || out[1919] != -12000)
        return 6;
    nav[0] = system_tone[0] = 32767;
    nav[319] = system_tone[319] = -32768;
    mix_render(state, 0, nav, system_tone, out);
    if (out[0] != 32767 || out[1919] != -32768)
        return 7;
    mix_render((I30MixState){0}, 0, 0, 0, out);
    return out[0] || out[1919] ? 8 : 0;
}
