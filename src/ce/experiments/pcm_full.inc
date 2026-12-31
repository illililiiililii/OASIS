/* Both stereo blocks have been validated by i30_pcm_prepare_view.
 * Keep any partial tail, policy gain or unmixed view on the generic path.
 * Byte loads also cover unaligned buffers on the scalar CE build. */
#if !defined(OASIS_REVERSE_LEVEL)
    if (selected == 3U && q->attenuate_media && q->used[1] == I30_MIX_BLOCK_BYTES) {
        const uint8_t *music = q->pcm[I30_MIX_MEDIA];
        const uint8_t *guide = q->pcm[I30_MIX_GUIDANCE];
        for (size_t i = 0; i < I30_MIX_BLOCK_BYTES; i += 2U) {
            unsigned m = music[i] | ((unsigned)music[i + 1] << 8);
            unsigned g = guide[i] | ((unsigned)guide[i + 1] << 8);
            int32_t a = (int32_t)(m ^ 0x8000U) - 32768;
            int32_t b = (int32_t)(g ^ 0x8000U) - 32768;
            /* Keep C truncation toward zero, including -1, -2 and -3. */
            int32_t sum = a / 4 + b;
            if (sum > 32767) sum = 32767;
            if (sum < -32768) sum = -32768;
            output[i] = (uint8_t)sum;
            output[i + 1] = (uint8_t)((uint16_t)sum >> 8);
        }
        return i30_pcm_claim(q, selected, ticket);
    }
#endif
