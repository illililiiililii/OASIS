/* Annex B startup gate. A parameter-only AU primes the new decoder.
 * Only the decoder itself can validate syntax and produce a picture. */
static int admit58(unsigned *params, unsigned *ready, const unsigned char *p, unsigned n)
{
    if (*ready) return 1;
    unsigned mask = *params;
    int config = 0;
    for (unsigned i = 0; i + 4 < n; ++i) {
        if (p[i] || p[i+1] || p[i+2] != 1) continue;
        unsigned kind = p[i+3] & 31;
        if (p[i+3] & 128) return 0;
        if (kind == 7 || kind == 8) {
            mask |= 1U << (kind - 7);
            config = 1;
        } else if (kind == 5 && mask == 3) {
            *ready = 1;
            return 1;
        } else if (kind != 6 && kind != 9) {
            return 0;
        }
        i += 3;
    }
    *params = mask;
    return config;
}
