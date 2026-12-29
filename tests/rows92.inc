/* Only the 800x480 aligned PC surface, after the original capacity checks.
 * No copy crosses the supplied row. Other formats retain the libc path. */
#if !defined(OASIS_PC_ROWS92) || defined(I30_DEVICE_BUILD) || !defined(__arm__) || defined(__thumb__)
#error PC ARM surface trial only
#endif
    if (row==1600 && geometry->height==480 && stride==row &&
        !((reinterpret_cast<uintptr_t>(source) | reinterpret_cast<uintptr_t>(surface)) & 3U)) {
        auto *d=surface;
        const auto *s=source;
        unsigned remaining=768000U/32U;
        __asm__ volatile (
            "1:\n\t"
            "ldmia %[src]!, {r2-r8,r10}\n\t"
            "stmia %[dst]!, {r2-r8,r10}\n\t"
            "subs %[n], %[n], #1\n\t"
            "bne 1b"
            : [src] "+&r"(s), [dst] "+&r"(d), [n] "+&r"(remaining)
            :
            : "r2","r3","r4","r5","r6","r7","r8","r10","cc","memory");
        return 1;
    }
