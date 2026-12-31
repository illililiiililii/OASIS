/* Private ARM handoff for R13 stock-file retention. The caller owns both DIBs
 * and the verified source and pack. Never replace the OEM cache entry. */
#ifndef OASIS_ATLAS_PUBLISH_H
#define OASIS_ATLAS_PUBLISH_H
#if !defined(OASIS_ATLAS98_MODEL) || defined(I30_DEVICE_BUILD)
#error Isolated ARM resource tests only
#endif
#include <stdint.h>

typedef struct {
    uint32_t serial, id, stock, private_bitmap;
} AtlasPending;

/* The private bitmap is newly allocated, owns stage, and has no other reader.
 * Use a fresh zeroed ticket for each job. No file/cache or display lock is
 * required across decompression. Success only prepares a private candidate. */
static inline int atlas_prepare(AtlasPending *job, uint32_t stock, uint32_t bitmap,
    const uint8_t *pack, uint32_t size, uint32_t id, uint32_t offset,
    const uint32_t *src, uint32_t bytes, uint32_t *stage, uint32_t capacity,
    const volatile uint32_t *owner, uint32_t serial, Atlas98Crc crc,
    Atlas98Decode decode, uint32_t *scratch, uint32_t available)
{
    const uintptr_t t=(uintptr_t)job;
    if (!av98_range(t,sizeof(*job)) ||
        !av98_apart(t,sizeof(*job),(uintptr_t)stage,capacity) ||
        !av98_apart(t,sizeof(*job),(uintptr_t)src,bytes) ||
        !av98_apart(t,sizeof(*job),(uintptr_t)pack,size) ||
        !av98_apart(t,sizeof(*job),(uintptr_t)scratch,available) ||
        !av98_apart(t,sizeof(*job),(uintptr_t)owner,4) ||
        job->serial || !stock || !bitmap || stock==bitmap ||
        !av99_picture(pack,size,id,offset,src,bytes,stage,capacity,owner,serial,
                      crc,decode,scratch,available))
        return 0;
    job->stock=stock;
    job->private_bitmap=bitmap;
    job->id=id;
    job->serial=serial;
    return 1;
}

/* Consume exactly once under the same lock that grants display ownership.
 * current is a non-recycled generation of the file, DIB and display lease.
 * Transfer the private handle inside that lock or discard it. A stale request
 * must never trigger even an OEM redraw over reverse or other priority UI. */
static inline uint32_t atlas_take_locked(AtlasPending *job, uint32_t current,
    uint32_t id, uint32_t stock, uint32_t permitted, uint32_t priority)
{
    if (!job) return 0;
    const uint32_t serial=job->serial;
    job->serial=0;
    if (!serial || serial!=current || permitted!=1 || priority ||
        id!=job->id || !stock || stock!=job->stock || id>=675 ||
        (id>=177 && id<=179) || id==653 || id==665 || id==666 || id==674)
        return 0;
    return job->private_bitmap;
}
#endif
