/* OASIS GCF random reads, isolated prototype only. Never publish a partial
   destination. Caller must bind immutable stock, index and payload to their
   approved hashes, keep the workspace private and discard output on error. */
typedef unsigned int Word;
typedef unsigned char Byte;
typedef struct { Word pos, size, start, packed, crc; } Record;
typedef struct {
    const Record *index;
    Word count, payload;
    int (*fetch)(Word delta, Word start, Word n, Byte *out);
    int (*inflate)(Byte *out, Word *len, const Byte *source, Word n);
    Word (*crc)(Word seed, const Byte *bytes, Word n);
    Word cached; /* Initially 0. Never retain across opens, faults or handoffs. */
    Byte packed[33000], chunk[32768];
} Reader27;

static int range27(Reader27 *r, Word offset, Word n, Byte *dest) {
    if (!r || !r->index || !r->fetch || !r->inflate || !r->crc ||
        r->count!=3117 || r->payload!=1700867 || offset>49280201u ||
        n>49280201u-offset || (!dest && n)) return 0;
    Word low=0,high=r->count;
    while(low<high) {
        Word mid=low+((high-low)>>1);
        if(r->index[mid].pos<=offset) low=mid+1;
        else high=mid;
    }
    if(!low) return 0;
    for(Word i=low-1;n;i++) {
        if(i>=r->count) return 0;
        const Record *e=&r->index[i];
        if(!e->size || e->size>sizeof r->chunk || e->pos>offset ||
           offset-e->pos>=e->size || (i!=low-1 && e->pos!=offset) ||
           e->size>49280201u-e->pos) return 0;
        if(r->cached!=i+1) {
            r->cached=0;
            if(e->packed) {
                Word length=e->size;
                if(e->packed>sizeof r->packed || e->start>r->payload-e->packed ||
                   !r->fetch(1,e->start,e->packed,r->packed) ||
                   r->inflate(r->chunk,&length,r->packed,e->packed)!=0 || length!=e->size) return 0;
            } else if(e->start>48440320u-e->size ||
                      !r->fetch(0,e->start,e->size,r->chunk)) return 0;
            if(r->crc(0,r->chunk,e->size)!=e->crc) return 0;
            r->cached=i+1;
        }
        Word start=offset-e->pos, take=e->size-start;
        if(take>n) take=n;
        for(Word j=0;j<take;j++) dest[j]=r->chunk[start+j];
        dest+=take;
        offset+=take;
        n-=take;
    }
    return 1;
}

static int read27(Reader27 *r, Word offset, Word n, Byte *dest) {
    if(range27(r,offset,n,dest)) return 1;
    if(r) r->cached=0;
    return 0;
}
