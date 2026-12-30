/* ARM model for verified AV89 or AV99 bundles. No file, display or device access.
 * Caller pins the immutable pack and complete original GCF by SHA-256, checks
 * the directory with Atlas and AV99 links with verify, and holds both mappings and the request lease.
 * Only a fully verified private result may be offered for publication. */
#ifndef OASIS_ATLAS98_H
#define OASIS_ATLAS98_H
#if !defined(OASIS_ATLAS98_MODEL) || defined(I30_DEVICE_BUILD)
#error Isolated ARM resource tests only
#endif
#include <stdint.h>

enum { AV98_BYTES=2547485, AV99_BYTES=2173163, AV98_PICTURES=646, AV98_ROWS=2618,
       AV98_BLOCK=32768, AV98_INDEX=16+24*AV98_PICTURES,
       AV98_DATA=AV98_INDEX+8*AV98_ROWS };

typedef uint32_t (*Atlas98Crc)(uint32_t, const void *, uint32_t);
/* Return one only on exact consumption and exact output of a single stream. */
typedef int (*Atlas98Decode)(const void *, uint32_t, void *, uint32_t);

static inline uint32_t av98_word(const uint8_t *p)
{
    return p[0] | (uint32_t)p[1]<<8 | (uint32_t)p[2]<<16 | (uint32_t)p[3]<<24;
}

static inline int av98_range(uintptr_t p, uint32_t n)
{
    return p && !(p&3u) && n && n<=UINTPTR_MAX-p;
}

static inline int av98_apart(uintptr_t a,uint32_t n,uintptr_t b,uint32_t m)
{
    return a+n<=b || b+m<=a;
}

/* The caller supplies separate, word-aligned source and staging buffers.
 * On cancellation or any failure, discard the whole stage. Recheck the
 * generation again at presentation under the caller's ownership lock. */
static inline int av_picture_impl99(const uint8_t *pack, uint32_t size,
                               uint32_t id, uint32_t offset, const uint32_t *src,
                               uint32_t bytes, uint32_t *stage, uint32_t capacity,
                               const volatile uint32_t *owner, uint32_t serial,
                               Atlas98Crc crc, Atlas98Decode decode,
                               uint32_t *scratch, uint32_t available)
{
    const uintptr_t p=(uintptr_t)pack, s=(uintptr_t)src, d=(uintptr_t)stage;
    const uintptr_t g=(uintptr_t)owner;
    const uintptr_t w=(uintptr_t)scratch;
    if (!crc || !decode || !serial || size!=(w ? AV99_BYTES : AV98_BYTES) || id>=675 ||
        (id>=177 && id<=179) || id==653 || id==665 || id==666 || id==674 ||
        !bytes || bytes>768000 || (bytes&3u) || capacity<bytes || offset>78216449u-bytes ||
        !av98_range(p,size) || !av98_range(s,bytes) || !av98_range(d,capacity) ||
        !av98_range(g,4) || !av98_apart(p,size,s,bytes) || !av98_apart(p,size,d,capacity) ||
        !av98_apart(s,bytes,d,capacity) || !av98_apart(g,4,d,capacity) ||
        !av98_apart(g,4,p,size) || !av98_apart(g,4,s,bytes) || *owner!=serial)
        return 0;
    if (w && (available!=AV98_BLOCK || !av98_range(w,available) ||
              !av98_apart(w,available,p,size) || !av98_apart(w,available,d,capacity) ||
              !av98_apart(w,available,s,bytes) || !av98_apart(w,available,g,4)))
        return 0;
    if (av98_word(pack)!=(w ? 0x39395641u : 0x39385641u) || av98_word(pack+4)!=AV98_PICTURES ||
        av98_word(pack+8)!=AV98_ROWS || av98_word(pack+12)!=size-AV98_DATA)
        return 0;
    uint32_t lo=0, hi=AV98_PICTURES;
    while (lo<hi) {
        uint32_t mid=(lo+hi)/2;
        if (av98_word(pack+16+24*mid)<id) lo=mid+1;
        else hi=mid;
    }
    if (lo==AV98_PICTURES) return 0;
    const uint8_t *entry=pack+16+24*lo;
    const uint32_t row=av98_word(entry+20);
    if (av98_word(entry)!=id || av98_word(entry+4)!=offset ||
        av98_word(entry+8)!=bytes || row>AV98_ROWS-(bytes+AV98_BLOCK-1)/AV98_BLOCK)
        return 0;

    uint32_t before=0, after=0;
    for (uint32_t i=0;i<bytes;i+=AV98_BLOCK) {
        uint32_t n=bytes-i<AV98_BLOCK ? bytes-i : AV98_BLOCK;
        if (*owner!=serial) return 0;
        before=crc(before,src+i/4,n);
    }
    if (before!=av98_word(entry+12)) return 0;
    for (uint32_t i=0;i<bytes;i+=AV98_BLOCK) {
        if (*owner!=serial) return 0;
        uint32_t n=bytes-i<AV98_BLOCK ? bytes-i : AV98_BLOCK;
        const uint8_t *block=pack+AV98_INDEX+8*(row+i/AV98_BLOCK);
        uint32_t a=av98_word(block), b=av98_word(block+4), op=b>>16, count=b&65535u;
        uint32_t *out=stage+i/4;
        const uint32_t *in=src+i/4;
        if (op==2) {
            if (a || count) return 0;
            for (uint32_t j=0;j<n/4;j++) out[j]=in[j];
        } else {
            if (!count || count>AV98_BLOCK || a>size-AV98_DATA-count) return 0;
            if (op>=3) {
                /* An independent stream supplies the base before its own
                 * source XOR. One extra block only. No recursive requests. */
                uint32_t ref=(op-3)/2;
                if (!w || ref>=AV98_ROWS) return 0;
                const uint8_t *base=pack+AV98_INDEX+8*ref;
                uint32_t x=av98_word(base), y=av98_word(base+4), m=y&65535u;
                if ((y>>16)>1 || !m || m>AV98_BLOCK || x>size-AV98_DATA-m ||
                    decode(pack+AV98_DATA+x,m,out,n)!=1 || *owner!=serial ||
                    decode(pack+AV98_DATA+a,count,scratch,n)!=1 || *owner!=serial)
                    return 0;
                for (uint32_t j=0;j<n/4;j++) out[j]^=scratch[j];
                op=(op-3)&1u;
            } else if (decode(pack+AV98_DATA+a,count,out,n)!=1 || *owner!=serial)
                return 0;
            if (op==1)
                for (uint32_t j=0;j<n/4;j++) out[j]^=in[j];
        }
        if (*owner!=serial) return 0;
        after=crc(after,out,n);
    }
    return after==av98_word(entry+16) && *owner==serial;
}

static inline int av98_picture(const uint8_t *pack, uint32_t size,
                               uint32_t id, uint32_t offset, const uint32_t *src,
                               uint32_t bytes, uint32_t *stage, uint32_t capacity,
                               const volatile uint32_t *owner, uint32_t serial,
                               Atlas98Crc crc, Atlas98Decode decode)
{
    return av_picture_impl99(pack,size,id,offset,src,bytes,stage,capacity,owner,serial,
                             crc,decode,0,0);
}

static inline int av99_picture(const uint8_t *pack, uint32_t size,
                               uint32_t id, uint32_t offset, const uint32_t *src,
                               uint32_t bytes, uint32_t *stage, uint32_t capacity,
                               const volatile uint32_t *owner, uint32_t serial,
                               Atlas98Crc crc, Atlas98Decode decode,
                               uint32_t *scratch, uint32_t available)
{
    return scratch && av_picture_impl99(pack,size,id,offset,src,bytes,stage,capacity,owner,
                                         serial,crc,decode,scratch,available);
}
#endif
