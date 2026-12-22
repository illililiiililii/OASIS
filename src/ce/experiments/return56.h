/* PC candidate. An unsolicited re-grant on the old stream must survive a
 * transient map reveal while stock changes source. Never delay NATIVE,
 * solicited replies or the first grant of a new session. */
typedef struct { uint32_t since; int pending; } Return56;

static int defer_return56(Return56 *r, int returning, uint32_t now)
{
    if (!returning) {
        r->pending=0;
        return 0;
    }
    if (!r->pending) {
        r->since=now;
        r->pending=1;
    }
    /* All three observed FM transitions briefly exposed the map for
     * 452..580 guest ms. This is not a phone protocol timeout. */
    if (now-r->since < 650U) return 1;
    r->pending=0;
    return 0;
}
