"""Native clock desktop fast path. The reference kernel owns exceptional and I/O blocks."""
from emulate_gd13my import KernelRun, NO_DEADLINE, UC_ARM_REG_CPSR, exception_entry


def service_desktop(self, cpu, address, size, data):
    # The native block counter and the next poll deadline are stable inside
    # this callback until a device, IRQ or exception handler runs.
    clock = self._native_clock
    watches = self.guest_exceptions
    intc = self.irq_controller
    io = self.next_poll_units
    if (clock is None or not self.virtual_timer or intc is None or io is None
            or watches.prefetch_return is not None or watches.vfp_retries
            or clock.watch_vfp or clock.prefetch_pc != NO_DEADLINE):
        return KernelRun.service_block(self, cpu, address, size, data)
    units = clock.units
    if units >= io or units < self.irq_poll_at:
        return KernelRun.service_block(self, cpu, address, size, data)

    # Same IRQ cadence and ordering as poll_irq. Even masked timers retain
    # their side effects through the controller's full pending() traversal.
    self.irq_poll_at = units + 1024
    cpsr = cpu.reg_read(UC_ARM_REG_CPSR)
    if not cpsr & 0x80 and intc.active is None:
        pending = intc.pending()
        if pending:
            intc.active = pending[0]
            self.irq_counts[intc.active] += 1
            exception_entry(cpu, cpsr, address, vector_offset=0x18, mode=0x12, return_offset=4, mask_async=True)
    # Re-read deadlines after an IRQ. A device poll can switch the USB clock.
    if self.next_poll_units is not None and clock.units >= self.next_poll_units:
        self.poll_devices(cpu)
    io = self.next_poll_units
    irq = self.irq_poll_at if self.irq_controller is not None else NO_DEADLINE
    self._service_at = irq if io is None or irq < io else io
    clock.service_at = self._service_at
    if watches.prefetch_return is not None or watches.vfp_retries:
        self.refresh_clock_watch()
