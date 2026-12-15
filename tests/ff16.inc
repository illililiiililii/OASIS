/* OASIS bench. FF10's CPU-owned I420 planes to the private staging
 * packet, never MMIO or a locked overlay. No changes to color or pitch. */
#if defined(__thumb__) || !defined(__arm__) || defined(I30_DEVICE_BUILD)
#error ARM-mode isolated test only
#endif
static __attribute__((noinline)) int ff10_copy(uint8_t *dst, const unsigned *p)
{
    /* Validate every plane before touching even the luma destination. */
    if (!dst || !p || p[0]!=800 || p[1]!=480 || (uintptr_t)dst>UINT32_MAX-576000U)
        return 0;
    for (unsigned i=0; i<3; ++i) {
        const unsigned w=i?400U:800U, h=i?240U:480U;
        const unsigned src=p[2+i], stride=p[5+i];
        if (!src || stride<w || stride>4096 || src>UINT32_MAX-h*stride)
            return 0;
        if (src<(uintptr_t)dst+576000U && (uintptr_t)dst<src+(h-1)*stride+w)
            return 0;
    }
    for (unsigned i=0; i<3; ++i) {
        const unsigned w=i?400U:800U, h=i?240U:480U, stride=p[5+i];
        const uint8_t *src=(const uint8_t *)(uintptr_t)p[2+i];
        if (((uintptr_t)dst | (uintptr_t)src | stride) & 3U) {
            for (unsigned y=0; y<h; ++y,dst+=w)
                __builtin_memcpy(dst,src+y*stride,w);
            continue;
        }
        for (unsigned y=0; y<h; ++y) {
            const uint8_t *in=src+y*stride;
            unsigned count=w/80;
            /* Both active row sizes are integral multiples of 80 bytes.
             * Leave r9/r11 and all coprocessor registers untouched. */
            __asm__ volatile (
                "1:\n\t"
                "ldmia %[in]!, {r2-r6,r8,r10,r12}\n\t"
                "stmia %[out]!, {r2-r6,r8,r10,r12}\n\t"
                "ldmia %[in]!, {r2-r6,r8,r10,r12}\n\t"
                "stmia %[out]!, {r2-r6,r8,r10,r12}\n\t"
                "ldmia %[in]!, {r2-r5}\n\t"
                "stmia %[out]!, {r2-r5}\n\t"
                "subs %[n], %[n], #1\n\t"
                "bne 1b"
                : [in] "+&r"(in), [out] "+&r"(dst), [n] "+&r"(count)
                : : "r2","r3","r4","r5","r6","r8","r10","r12","cc","memory");
        }
    }
    return 1;
}
