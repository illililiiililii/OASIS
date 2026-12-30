/* PC ARM atlas consumer. Caller has already authenticated the full inputs,
 * checked alignment and disjoint extents, decoded both streams, and
 * rechecked the lease. The stage is private until the final CRC succeeds. */
#if !defined(OASIS_ATLAS98_MODEL) || defined(I30_DEVICE_BUILD)
#error Isolated resource packing model only
#endif
static inline void av130_merge(uint32_t *restrict stage, const uint32_t *restrict delta,
                               const uint32_t *restrict original, uint32_t words,
                               unsigned use_original)
{
    if (use_original) {
        for (uint32_t j=0;j<words;++j)
            stage[j]^=delta[j]^original[j];
    } else {
        for (uint32_t j=0;j<words;++j)
            stage[j]^=delta[j];
    }
}
