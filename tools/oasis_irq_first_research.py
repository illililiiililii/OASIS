"""Research-only IRQ first result without allocating a pending list.

Every source is still sampled in the original order, including masked timers.
This is not installed in the production emulator by importing this module.
"""


def first_pending(controller):
    checks = controller._irq_checks
    if checks is None:
        pending = controller.pending()  # Preserve initialization and all side effects.
        return pending[0] if pending else None
    first = None
    for irq, sample, routed in checks:
        if sample() and routed and first is None:
            first = irq
    return first
