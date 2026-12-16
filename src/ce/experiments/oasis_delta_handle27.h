/* OASIS .061 delta file lifecycle. One serialized UI owner per reader.
   Caller provides a persistent slot, pinned immutable backing and CE thread ID.
   Try-lock never waits. A busy close is NOT permission to free the backing. */
#ifndef OASIS_DELTA_HANDLE27_H
#define OASIS_DELTA_HANDLE27_H
#include "oasis_delta27.h"

typedef struct {
    volatile long busy;
    Word epoch, owner, cursor;
    Reader27 *reader;
} File27;

typedef long (*Cas27)(volatile long *,long,long);
enum { OPEN27=1, READ27, SEEK27, TELL27, CLOSE27, HEADER27 };
typedef struct {
    Word op, owner, epoch, length;
    Reader27 *reader;
    Byte *out;
    Word result;
} Request27;

/* Private, only while the caller owns busy. */
static int operate27(File27 *f, Request27 *q) {
    int ok=0;
    if(f->reader && f->epoch==q->epoch && f->owner==q->owner) {
        switch(q->op) {
        case SEEK27:
            if(q->length>49280201u) break;
            f->cursor=q->length;
            /* fall through */
        case TELL27:
            q->result=f->cursor;
            ok=1;
            break;
        case READ27:
            if(read27(f->reader,f->cursor,q->length,q->out)) {
                f->cursor+=q->length;
                q->result=q->length;
                ok=1;
            }
            break;
        case CLOSE27:
            f->reader->cached=0;
            f->reader=0;
            f->cursor=f->owner=0;
            ok=1;
            break;
        }
    }
    return ok;
}

/* Caller owns request and output even on contention. Never hold this lock
   across a UI wait. Return 0 invalidates the entire output of that request. */
static inline int file27(File27 *f, Request27 *q, Cas27 cas) {
    if(!q) return 0;
    q->result=0;
    if(!f || !cas || !q->owner) return 0;
    if(cas(&f->busy,1,0)!=0) return 0;
    int ok=0;
    /* Only for the .061 0x2978e4 header call. This path can return
       after a short read without closing. Never publish a handle here.
       Backing remains pinned by the caller across both loader phases. */
    if(q->op==HEADER27) {
        if(!f->reader && q->reader && !q->epoch && q->length==44 && q->out) {
            q->reader->cached=0;
            ok=read27(q->reader,0,44,q->out);
            q->reader->cached=0;
            if(ok) q->result=44;
        }
    } else if(q->op==OPEN27) {
        if(!f->reader && q->reader && !q->epoch && f->epoch!=0xffffffffu) {
            f->owner=q->owner;
            f->cursor=0;
            f->reader=q->reader;
            f->reader->cached=0;
            q->result=++f->epoch;
            ok=1;
        }
    } else {
        ok=operate27(f,q);
    }
    if(cas(&f->busy,0,1)!=1) return 0;
    return ok;
}
#endif
