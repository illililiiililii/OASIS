/* Offline arithmetic fixture only. ARM AAPCS leaf, 16 luma samples x 2 rows.
 * (y0, y1, u, v, dst0, dst1). No surface, mode writes or dispatch. */
.syntax unified
.arch armv7-a
.fpu neon
.arm
.text
.global pair47
pair47:
    vld1.8 {d0-d1}, [r0]
    vld1.8 {d4-d5}, [r1]
    vld1.8 {d2}, [r2]
    vld1.8 {d3}, [r3]
    vzip.8 d2, d3
    vmov q3, q1
    vzip.8 q1, q0
    vzip.8 q3, q2
    ldr r0, [sp]
    ldr r1, [sp, #4]
    vst1.8 {d2-d3}, [r0]!
    vst1.8 {d0-d1}, [r0]
    vst1.8 {d6-d7}, [r1]!
    vst1.8 {d4-d5}, [r1]
    bx lr
