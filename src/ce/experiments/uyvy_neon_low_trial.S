/* Synthetic lab only. One row, width positive and divisible by 16. Caller
 * guarantees stable planes, independent output, and a genuinely safe VFP
 * context. Does not enable CPACR/FPEXC or perform capability checks. */
.syntax unified
.arch armv7-a
.fpu neon
.arm
.text
.global uyvy_neon_low_row
.type uyvy_neon_low_row,%function
uyvy_neon_low_row:
    push {r4,lr}
    ldr r4,[sp,#8]
1:
    vld1.8 {d0},[r1]!
    vld1.8 {d1},[r2]!
    vzip.8 d0,d1
    vld1.8 {d2,d3},[r0]!
    vst2.8 {d0,d2},[r3]!
    vst2.8 {d1,d3},[r3]!
    subs r4,r4,#16
    bne 1b
    pop {r4,pc}
.size uyvy_neon_low_row,.-uyvy_neon_low_row
