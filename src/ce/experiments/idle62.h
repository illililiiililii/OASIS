/* AAP ping only after a yielded stream has actually stopped. The USB
 * deadline is renewed solely by the existing successful IN path. */
#ifndef OASIS_IDLE62_H
#define OASIS_IDLE62_H
#include <stdint.h>
typedef struct {
    uint32_t since, serial, pending;
    int armed;
} Idle62;

static inline uint32_t quiet62(Idle62 *q, uint32_t now, int background)
{
    if (!background) {
        q->armed=0;
        q->pending=0;
    } else if (!q->armed) {
        q->armed=1;
        q->since=now;
    } else if (!q->pending && now-q->since>=7000U && q->serial<0x7fffffffU) {
        /* Music rejoin uses only tags 1..INT32_MAX. */
        q->pending=0x80000000U | ++q->serial;
        q->since=now;
        return q->pending;
    }
    return 0;
}
static inline int echo62(Idle62 *q, const uint8_t *msg, unsigned n)
{
    if (!q->pending || n!=8 || msg[0] || msg[1]!=12 || msg[2]!=8)return 0;
    uint32_t expected=q->pending;
    for (unsigned i=3;i<8;i++) {
        if (msg[i]!=((expected&127U) | (i==7 ? 0U : 128U)))return 0;
        expected>>=7;
    }
    q->pending=0;
    return 1;
}
#endif
