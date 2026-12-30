/* The RGB565 words remain naturally aligned. Consecutive byte counts
 * follow the color table. Both arrays have the same build-verified length. */
enum { COAST_RUNS103=8548, COAST_PIXELS103=352*128 };
static unsigned expand_coast103(uint16_t *out,const uint16_t *colors)
{
    const uint8_t *count=(const uint8_t *)(colors+COAST_RUNS103);
    unsigned used=0;
    for (unsigned i=0;i<COAST_RUNS103;i++) {
        unsigned n=count[i];
        if (!n || n>COAST_PIXELS103-used) return 0;
        uint16_t pixel=colors[i];
        do { out[used++]=pixel; } while (--n);
    }
    return used==COAST_PIXELS103 ? used:0;
}
