/* Offline only: one serial tic6x interpreter per process. No guest accesses.
 * Capture operations between the last committed UYVY store and mailbox post.
 * Fixed 800x480 AA replay destination, not the DMB or hardware address map. */
#include <stdint.h>
static struct {
    uint32_t stores, pc, final_addr, arena_reads, surface_reads, mar83_reads;
    uint32_t last_load, last_load_pc, queue_reads, cache_ops, global_wbinv;
    uint32_t range_ops, wbar, words, previous_mar, mar_at_store;
    uint32_t queue_mar, global_polls, after_global_queue, after_global_mar83;
    uint32_t post_poll_queue, post_poll_mar83, post_poll_surface;
    uint32_t last_queue_pc, last_queue_addr;
    uint32_t post_poll_region[8]; /* bits indexed by DSP VA[31:24] */
} obs36;
static uint32_t mar83, queue_hi=0x6010, mar_queue=UINT32_MAX;
void oasis36_begin(uint32_t pa) {
    queue_hi=pa>>16;
    mar_queue=UINT32_MAX;
    mar83=0;
    obs36=(typeof(obs36)){0};
}
static inline void observe36_read(uint32_t a,uint32_t pc) {
    if (!obs36.stores) return;
    if (obs36.global_wbinv) {
        if (a==0x01845004) ++obs36.global_polls;
        if ((a>>16)==queue_hi) ++obs36.after_global_queue;
        if ((a>>24)==0x83) ++obs36.after_global_mar83;
        if (obs36.global_polls) {
            obs36.post_poll_region[a>>29] |= UINT32_C(1)<<((a>>24)&31);
            if ((a>>16)==queue_hi) ++obs36.post_poll_queue;
            if ((a>>24)==0x83) ++obs36.post_poll_mar83;
            if (a>=0x83700000 && a<0x83700000+768000) ++obs36.post_poll_surface;
        }
    }
    if (a>=0x83600000 && a<0x83c00000) ++obs36.arena_reads;
    if (a>=0x83700000 && a<0x83700000+768000) ++obs36.surface_reads;
    if ((a>>24)==0x83) {
        ++obs36.mar83_reads;
        obs36.last_load=a;
        obs36.last_load_pc=pc;
    }
    if ((a>>16)==queue_hi) {
        ++obs36.queue_reads;
        obs36.last_queue_pc=pc;
        obs36.last_queue_addr=a;
        obs36.queue_mar=mar_queue;
    }
}
static inline void observe36_store(uint32_t a,uint32_t v,uint32_t pc) {
    if (a==0x01848000+4*(queue_hi>>8)) mar_queue=v;
    if (a==0x01848000+4*0x83) { mar83=v; obs36.previous_mar=v; }
    if (a>=0x83700000 && a<0x83700000+768000) {
        obs36=(typeof(obs36)){.stores=obs36.stores+1,.pc=pc,.final_addr=a,.mar_at_store=mar83};
    }
    if (!obs36.stores) return;
    if (a>=0x01844000 && a<0x01846000) ++obs36.cache_ops;
    if (a==0x01845004 && (v&1)) {
        ++obs36.global_wbinv;
        obs36.global_polls=obs36.after_global_queue=obs36.after_global_mar83=0;
        obs36.post_poll_queue=obs36.post_poll_mar83=obs36.post_poll_surface=0;
        __builtin_memset(obs36.post_poll_region,0,sizeof(obs36.post_poll_region));
    }
    if (a==0x01844000 || a==0x01844010) obs36.wbar=v;
    if (a==0x01844004 || a==0x01844014) {
        obs36.words=v;
        if (obs36.wbar<0x83700000+768000 && (uint64_t)obs36.wbar+4ull*v>0x83700000)
            ++obs36.range_ops;
    }
}
uint32_t oasis36_snapshot(uint32_t *out, uint32_t bytes) {
    if (!out || bytes!=sizeof(obs36)) return 0;
    __builtin_memcpy(out,&obs36,sizeof(obs36));
    obs36=(typeof(obs36)){0};
    return sizeof(obs36);
}
