.syntax unified
.arch armv4t
.arm
.text
.global _start
_start:
    /* After stock hmiDispatchMessage, before the next hmiGetMessage. */
    push {r4,lr}
    mov r4, sp
    bic sp, sp, #7
    bl oasis_bt_poll
    mov sp, r4
    pop {r4,lr}
    add r0, sp, #0
    b bt_resume

.global bt_metadata
bt_metadata:
    /* 0x65b50 keeps the attribute and payload in r6 and r5. */
    push {r0,r4,ip,lr}
    mov r4, sp
    bic sp, sp, #7
    mov r0, r6
    mov r1, r5
    bl oasis_bt_metadata
    mov sp, r4
    pop {r0,r4,ip,lr}
    pop {r4-r7,pc}
