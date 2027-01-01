.syntax unified
.arch armv4t
.arm
.text
.global _start
_start:
    push    {r5,lr}
    mov     r5, sp
    bic     sp, sp, #7
    bl      i30_home_publish_radio
    mov     sp, r5
    pop     {r5,lr}
    mov     r0, r8
    b       av_resume

.global av_clock_short
av_clock_short:
    push    {r0-r3,r4,lr}
    mov     r4, sp
    bic     sp, sp, #7
    mov     r0, r5
    bl      i30_home_clock_key
    mov     sp, r4
    cmp     r0, #0
    pop     {r0-r3,r4,lr}
    bne     av_dispatch_end
    ldr     r3, =stock_clock_power_iat
    b       av_clock_resume

.global av_usb_load_status
av_usb_load_status:
    push    {r0-r3,ip,lr}
    bl      i30_home_usb_load
    pop     {r0-r3,ip,lr}
    ldr     r3, [r4, #0x5c]
    b       av_usb_load_resume

#ifdef OASIS_REAR81
/* Only the offline .061 camera fixture. No mutable render state: the
 * return address identifies this one layer call, even across preemption.
 * The renderer saved r4 and lr above 20 bytes of locals at 0x78cb0. */
.global first_layer81
first_layer81:
    cmp     r0, #1                  /* FillRect returned success */
    bne     9f
    ldr     ip, [sp, #52]
#ifdef OASIS_PC_DISPATCH14
    /* .061 message 29: the stock path re-applies the full transparent
     * layer before exposing the camera. Reuse the existing opaque path
     * only for its exact nested call, renderer, window and private DC. */
    ldr     r2, =0x79c38
    cmp     ip, r2
    bne     6f
    ldr     ip, [sp, #68]
    ldr     r2, =0x53588
    cmp     ip, r2
    bne     9f
    ldr     r1, [sp, #56]
    cmp     r1, #1                 /* null leaves NE and carry clear */
    ldrhs   ip, [r1, #0x2c]
    cmphs   ip, r4
    bne     9f
    ldr     ip, [r1, #8]
    cmp     ip, #1
    ldrhs   r2, [sp, #28]
    cmphs   r2, ip
    bne     9f
    ldr     ip, [r1, #0x30]
    cmp     ip, #1
    bne     9f
    b       7f
6:
#endif
    ldr     r2, =rear_return81
    cmp     ip, r2
    bne     9f
    ldr     r1, [sp, #20]          /* caller is camera paint only */
    ldr     ip, [r1, #0x2c]
    cmp     ip, r4
    bne     9f
    ldr     ip, [r1, #0x30]
    cmp     ip, #0
    bne     9f
7:
    cmp     r5, #0
    beq     9f
    cmp     r9, #1                  /* private compatible DC */
    bne     9f
    ldr     ip, [r4, #0x44]
    cmp     ip, #1
    bne     9f
    ldr     ip, [r4, #0x64]
    cmp     ip, #0
    bne     9f
    ldr     ip, [r4, #0x6c]
    cmp     ip, #1
    bne     9f
    ldr     r0, [r4, #0x68]
    cmp     r0, #0
    beq     9f
    ldr     ip, [r0, #4]
    cmp     ip, #3
    bne     9f
    ldr     ip, [r0, #8]
    cmp     ip, #0
    blt     9f
    ldr     ip, [r0, #0x3c]
    cmp     ip, #0
    bne     9f
    ldr     r2, [r0, #0x20]       /* same bitmap object as 0x7f014 */
    cmp     r2, #0
    beq     9f
    ldr     r2, [r0, #0x38]
    cmp     r2, #0
    beq     9f
    ldr     ip, [r0, #0x30]
    cmp     ip, #0
    bne     9f
    ldr     ip, [r2]                /* source X at index zero */
    cmp     ip, #0
    bne     9f
    ldr     ip, [r0, #0x28]
    ldr     r2, =0xc600ff
    cmp     ip, r2
    bne     9f
    .macro full81 base, offset
    ldr     ip, [\base, #\offset]
    ldr     r2, [\base, #(\offset+4)]
    orrs    ip, ip, r2
    bne     9f
    ldr     ip, [\base, #(\offset+8)]
    cmp     ip, #800
    bne     9f
    ldr     ip, [\base, #(\offset+12)]
    cmp     ip, #480
    bne     9f
    .endm
    full81 r4, 0x1c
    full81 r0, 0x10
    mov     r6, #0
    mov     r7, #0
    mov     r1, r5
    bl      rear_layer81
first_return81:
    b       rear_after81            /* original callbacks and cleanup */
9:
    ldr     r3, [r4, #0x44]
    b       rear_fill81

.global layer_test81
layer_test81:
    adr     ip, first_return81
    cmp     lr, ip
    beq     rear_plain81            /* stock opaque branch, same bitmap */
    tst     r3, #2
    b       rear_test81
#endif

#ifdef OASIS_PC_REAR14
/* Offline .061: if stock already reports reverse, prepare its one existing
 * warning layer before its first paint. Do not invalidate or present here.
 * Leave the original state notification, window, DMA and cleanup intact. */
.global rear_ready14
rear_ready14:
    push    {r0-r8,ip,lr}
    mov     r8, sp
    bic     sp, sp, #7
    cmp     r3, #0
    bne     8f
    cmp     r0, #0
    beq     8f
    cmp     r1, #0
    beq     8f
    mov     r5, r0
    mov     r6, r1
    ldr     r7, [r5, #0x68]
    cmp     r7, #0
    beq     8f
    ldr     ip, =stock_rear_state14
    ldr     ip, [ip]
    cmp     ip, #0
    beq     8f
    mov     lr, pc
    bx      ip
    cmp     r0, #2
    bne     8f
    ldr     ip, [r4, #8]
    cmp     ip, r6
    bne     8f
    ldr     ip, [r4, #0x30]
    cmp     ip, #0
    bne     8f
    ldr     ip, [r4, #0x2c]
    cmp     ip, r5
    bne     8f
    ldr     ip, [r5, #0x68]
    cmp     ip, r7
    bne     8f
    ldr     ip, [r5, #0x44]
    cmp     ip, #1
    bne     8f
    ldr     ip, [r5, #0x6c]
    cmp     ip, #1
    bne     8f
    ldr     ip, [r5, #0x34]
    cmp     ip, #1
    bne     8f
    ldr     ip, [r7, #4]
    cmp     ip, #2
    bne     8f
    ldr     ip, [r7, #0x20]
    cmp     ip, #0
    beq     8f
    mov     r1, r0
    mov     r0, r4
    mov     r2, #0
    bl      stock_warning14
8:
    mov     sp, r8
    pop     {r0-r8,ip,lr}
    mov     r2, #0
    b       rear_next14
#endif

#ifdef OASIS_PAINT80
/* .061 offline only. On an actual show notification the stock renderer may
 * already have a pending update. Never create a dirty region or borrow a DC.
 * LR is the object at this site. The original return PC is on the stack. */
.global av_first_show80
av_first_show80:
    ldr     r3, [r2, #0x18]
    and     ip, r3, #0xc0
    cmp     ip, #0x40
    bne     rear_resume80
    ldr     ip, [lr, #0x30]
    cmp     ip, #0
    bne     rear_resume80
    push    {r0-r6,lr}
    mov     r4, sp
    bic     sp, sp, #7
    mov     r5, lr
    ldr     r6, [r5, #8]
    ldr     r0, [r2]
    cmp     r0, r6
    bne     1f
    cmp     r6, #0
    beq     1f
    bl      IsWindowVisible
    cmp     r0, #0
    beq     1f
    ldr     r0, [r5, #8]
    cmp     r0, r6
    bleq    UpdateWindow
1:
    mov     sp, r4
    pop     {r0-r6,lr}
    b       rear_resume80
#endif
