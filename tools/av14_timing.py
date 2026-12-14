"""Read-only observation of guest idle advances, MMC commands and projection progress."""
from time import perf_counter
from functools import reduce
from operator import xor
import sys
import av13_virtual as trial


def watch_uart(uart, log):
    # Keep the original deque, reader and IRQ behavior. Only count real pops.
    read = uart.read
    pending = None

    def arm(sequence, reverse):
        nonlocal pending
        if pending is not None:
            raise ValueError('Previous gear packet still pending')
        body = bytes((sequence, 0xe0, 3, 0x95, 4 if reverse else 0, 0))
        packet = bytes([0x16]) + body + bytes([reduce(xor, body)])
        pending = [len(uart.input), packet]

    def observe(offset, size):
        nonlocal pending
        if pending is None or offset != 0:
            return read(offset, size)
        before = len(uart.input)
        value = read(offset, size)
        if len(uart.input) == before:
            return value
        if pending[0]:
            pending[0] -= 1
            return value
        packet = pending[1]
        if packet[0] != value or before != len(uart.input)+1:
            raise ValueError('Unexpected MICOM bytes')
        pending[1] = packet[1:]
        if len(packet) == 8:
            log('uart_first')
        if not pending[1]:
            pending = None
            log('uart_last')
        return value

    uart.read = observe
    return arm


class Timed(trial.VirtualTiming):
    idle_units14 = 0
    polls14 = 0
    poll_seconds14 = 0.
    polls_with_data14 = 0

    def wake_from_idle(self, cpu, address, size, physical):
        before = self.clock_units
        super().wake_from_idle(cpu, address, size, physical)
        self.idle_units14 += self.clock_units - before

    def poll_devices(self, cpu):
        if self.clock_units < self.next_poll_units or not getattr(self, 'until13', 0):
            return super().poll_devices(cpu)
        start = perf_counter()
        self.polls14 += 1
        if self.card.position < len(self.card.payload):
            self.polls_with_data14 += 1
        super().poll_devices(cpu)
        self.poll_seconds14 += perf_counter() - start

    def log13(self, kind, **extra):
        card = self.card
        phone = self.phone_port
        if kind == 'observer':
            self.arm14 = watch_uart(self.micom.uart, self.log13)
        if kind in ('on','off'):
            self.arm14(self.micom.sequence, kind == 'on')
            extra['queued_before'] = len(self.micom.uart.input)
        if kind == 'on':
            self.idle_units14 = self.polls14 = self.polls_with_data14 = 0
            self.poll_seconds14 = 0.
        super().log13(kind, units=self.clock_units, idle=self.idle_units14,
                      wakes=self.idle_wakes, polls=self.polls14,
                      poll_seconds=self.poll_seconds14, pending_polls=self.polls_with_data14,
                      pending_bytes=max(0, len(card.payload)-card.position),
                      read_cmds=card.commands[17]+card.commands[18],
                      cmds=sum(card.commands.values()), sent=phone.sent, acks=phone.acks,
                      **extra)


if __name__ == '__main__':
    trial.VirtualTiming = Timed
    sys.exit(trial.main(*sys.argv[1:]))
