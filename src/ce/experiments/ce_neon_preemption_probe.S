/* ARMv7 diagnostic routine. No privileged instruction and no OS calls. */
.syntax unified
.arch armv7-a
.fpu neon
.arm
.text
.global i30_neon_pattern
.type i30_neon_pattern,%function
i30_neon_pattern:
    push {r4-r6, lr}
    vpush {d8-d15}
    mov r4, r0
    mov r5, r1
    mov r6, r2
    vldmia r4!, {d0-d15}
    vldmia r4, {d16-d31}
1:
    subs r6, r6, #1
    bne 1b
    vstmia r5!, {d0-d15}
    vstmia r5, {d16-d31}
    vpop {d8-d15}
    pop {r4-r6, pc}
.size i30_neon_pattern, .-i30_neon_pattern
