/* OASIS isolated PC/ARM experiment. Not a CE file hook.
   One persistent transaction slot per immutable reader. The caller must pin
   and authenticate the entire source/index/payload set until close or abort.
   Never share the inner File27 or mutable Reader27 with any other slot. */
#ifndef OASIS_DELTA_PAIR29_H
#define OASIS_DELTA_PAIR29_H
#include "oasis_delta_handle27.h"

enum { ABORT29=7 };
typedef struct {
    File27 file;
    Reader27 *pending;
    Word pending_owner;
} Pair29;

static int pair29(Pair29 *p, Request27 *q, Cas27 cas) {
    int ok=0;
    if (!q) return 0;
    q->result=0;
    if (!p || !cas || !q->owner || !q->reader) return 0;
    File27 *f=&p->file;
    if (cas(&f->busy,1,0)!=0) return 0;
    if (q->op==HEADER27) {
        if (!p->pending && !f->reader && f->epoch!=0xffffffffu && !q->epoch &&
            q->length==44 && q->out) {
            q->reader->cached=0;
            ok=read27(q->reader,0,44,q->out);
            q->reader->cached=0;
            if (ok) {
                p->pending=q->reader;
                p->pending_owner=q->owner;
                q->result=++f->epoch; /* token, NOT header byte count */
            }
        }
    } else if (p->pending) {
        if (q->epoch==f->epoch && q->owner==p->pending_owner &&
            q->reader==p->pending && (q->op==OPEN27 || q->op==ABORT29)) {
            if (q->op==OPEN27) {
                f->owner=q->owner;
                f->reader=q->reader;
                f->cursor=0;
                q->result=f->epoch;
            }
            p->pending=0;
            p->pending_owner=0;
            ok=1;
        }
    } else if (f->reader==q->reader && q->op>=READ27 && q->op<=CLOSE27) {
        ok=operate27(f,q);
    }
    if (cas(&f->busy,0,1)!=1) return 0;
    return ok;
}
#endif
