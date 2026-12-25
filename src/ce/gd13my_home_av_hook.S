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
