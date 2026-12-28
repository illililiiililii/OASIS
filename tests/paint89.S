/* Isolated .061 CE test. Linked only into a volatile PC overlay, not a kit.
 * One whole stock bitmap, existing BeginPaint DC, no extra layers or cleanup.
 * Original AV routine is a tail call on every ineligible/error path. */
#if !defined(PC_PAINT_89) || defined(I30_DEVICE_BUILD)
#error local CE test only
#endif
.syntax unified
.arm
.text
.global paint89, copy89, copied89, original89, success89
.macro check reg, offset, value
    ldr ip, [\reg, #\offset]
    cmp ip, #\value
    bne original89
.endm
.macro extent reg, offset
    check \reg, \offset, 0
    check \reg, (\offset+4), 0
    check \reg, (\offset+8), 800
    check \reg, (\offset+12), 480
.endm

paint89:
    push {r0-r8,lr}
    sub sp, sp, #24
    cmp r0, #0
    cmpne r1, #0
    cmpne r4, #0
    beq original89
    mov r6, r0
    mov r7, r1
    ldr ip, =0x530d0
    cmp lr, ip
    bne original89
    ldr ip, [r4, #0x2c]
    cmp ip, r6
    bne original89
    add ip, r4, #0x60
    cmp ip, r6
    bne original89
    check r4, 0x30, 0
    check r6, 0x18, 1
    extent r6, 0x1c
    check r6, 0x2c, 800
    check r6, 0x30, 480
    check r6, 0x34, 1
    check r6, 0x44, 1
    check r6, 0x48, 0
    check r6, 0x4c, 0
    check r6, 0x64, 0
    check r6, 0x6c, 1
    .irp pos, 0x74,0x7c,0x84,0x8c,0x94,0x9c,0xa4,0xac,0xbc,0xc4
    check r6, \pos, 0
    .endr
    ldr r8, [r6, #0x68]
    add ip, r6, #0xe4
    cmp r8, ip
    bne original89
    check r8, 4, 3
    check r8, 8, 0
    extent r8, 0x10
    check r8, 0x30, 0
    check r8, 0x3c, 0
    check r8, 0x5c, 0
    ldr r2, =0xc600ff
    ldr ip, [r8, #0x28]
    cmp ip, r2
    bne original89
    ldr r2, [r8, #0x38]
    cmp r2, #0
    beq original89
    check r2, 0, 0
    ldr r2, [r8, #0x20]
    cmp r2, #0
    beq original89
    /* Object +5 is an unaligned HBITMAP, as in .061 at 78080. */
    ldrb r5, [r2,#5]
    ldrb r1, [r2,#6]
    orr r5, r5, r1, lsl #8
    ldrb r1, [r2,#7]
    orr r5, r5, r1, lsl #16
    ldrb r1, [r2,#8]
    orrs r5, r5, r1, lsl #24
    beq original89
    mov r0, r7
    bl compatible89
    movs r4, r0
    beq original89
    mov r1, r5
    bl select89
    movs r8, r0
    beq drop89
    cmn r8, #1
    beq drop89

    mov r0, r7
    mov r1, #0
    mov r2, #0
    mov r3, #800
    mov ip, #480
    str ip, [sp]
    str r4, [sp,#4]
    str r1, [sp,#8]
    str r1, [sp,#12]
    ldr ip, =0xcc0020
    str ip, [sp,#16]
copy89:
    bl blt89
copied89:
    mov r5, r0
    mov r0, r4
    mov r1, r8
    bl select89
    mov r0, r4
    bl delete89
    cmp r5, #0
    beq original89
success89:
    /* Preserve stock renderer flag and return into the original owner. */
    mov r0, #1
    str r0, [r6,#0x34]
    add sp, sp, #24
    pop {r0-r8,pc}

drop89:
    mov r0, r4
    bl delete89
original89:
    add sp, sp, #24
    pop {r0-r8,lr}
    b render89
.ltorg
