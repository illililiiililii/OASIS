#ifndef OASIS_AAC50_H
#define OASIS_AAC50_H

/* PC negotiation sink only. Accept LC, 48 kHz, stereo, single raw block.
 * Check every ADTS extent, including an optional CRC field. No claim of
 * bitstream validity, CRC verification or successful decode. */
static unsigned o50_adts(const unsigned char *p, unsigned n)
{
    unsigned frames = 0;
    while (n) {
        if (n < 7 || p[0] != 255 || (p[1] & 0xf6) != 0xf0 ||
            (p[2] >> 6) != 1 || ((p[2] >> 2) & 15) != 3 ||
            (p[2] & 1) || (p[3] >> 6) != 2 || (p[6] & 3))
            return 0;
        unsigned size = ((p[3] & 3u) << 11) | (p[4] << 3) | (p[5] >> 5);
        if (size <= ((p[1] & 1) ? 7u : 9u) || size > n)
            return 0;
        ++frames;
        n -= size;
        p += size;
    }
    return frames;
}

#ifdef OASIS_LC78
/* step50 reuses exactly 1536 raw bytes. Check before opening a decoder
 * on a renewed START, including the CRC-present ADTS form. */
enum { LC78_RAW=1536, LC78_CAPACITY=LC78_RAW+9 };
static int owned78(const unsigned char *expected,const unsigned char *msg,unsigned size)
{
    if (!msg || msg!=expected || ((uintptr_t)msg&1u) || size<=10u+7u ||
        size>10u+LC78_CAPACITY || size>I30_TRIAL_PACKET_MAX)
        return 0;
    unsigned head=(msg[11]&1u)?7u:9u;
    return size<=10u+head+LC78_RAW && o50_adts(msg+10,size-10u)==1;
}
#endif

static int o50_asc(const unsigned char *p, unsigned n)
{
    /* AudioSpecificConfig: AOT 2, frequency index 3, configuration 2.
     * Extended GASpecificConfig or SBR is outside this probe. */
    return n == 2 && p[0] == 0x11 && p[1] == 0x90;
}
#endif
