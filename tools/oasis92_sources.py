"""Opt-in PC model. Coalesce side-effect-free register reads inside one IRQ source.

The original OmapIntc still visits every source, including masked timers, in order.
No device state or pending level is cached between calls.
"""
from contextlib import contextmanager
from struct import Struct

from gd13my_camera import CameraIsp
from gd13my_mmio import EmptyMcSpi, I2cBus, OmapIntc, ReadOnlyHsMmc, SdMaIrq

_pair=Struct('<II').unpack_from
_card=Struct('<III').unpack_from
_dma=Struct('<I12xI').unpack_from


def _isp(self):
    enable,status=_pair(self.data,0x0c)
    return bool(status & enable)


def _mcspi(self):
    status,enable=_pair(self.data,0x18)
    return bool(status & enable)


def _mmc(self):
    status,enable,signal=_card(self.data,0x130)
    return bool(status & enable & signal)


def _line(self):
    status,enable=_dma(self.dma.data,0x08+4*self.line)
    return bool(status & enable)


def _i2c(self):
    # Only the five low status and enable bits reach the IRQ pin.
    # BUSY is bit 12. FIFO direction is synthesized on every status read.
    data=self.data
    status=data[8]
    if self.remaining:
        status |= 16 if self.transmit else 8
    return bool(status & data[4] & 31)


_adapters={CameraIsp:_isp, EmptyMcSpi:_mcspi, ReadOnlyHsMmc:_mmc, SdMaIrq:_line, I2cBus:_i2c}
_original={cls:(cls.irq_pending,getattr(cls,'read',None)) for cls in _adapters}


def routed_sources(controller):
    return [irq for irq,dev in controller.sources.items()
            if type(dev) in _adapters and getattr(dev.irq_pending,'__func__',None) is _adapters[type(dev)]
            and controller.routes_irq(irq)]


@contextmanager
def packed_sources(controller):
    if not __debug__ or type(controller) is not OmapIntc:
        raise ValueError('plain OMAP model required')
    installed=[]
    try:
        for dev in controller.sources.values():
            cls=type(dev)
            adapter=_adapters.get(cls)
            if adapter is None:
                continue
            if ('irq_pending' in vars(dev) or 'read' in vars(dev)
                    or _original[cls]!=(cls.irq_pending,getattr(cls,'read',None))):
                raise ValueError('instrumented device requires normal dispatch')
            if cls is I2cBus and (dev.STAT,dev.RX,dev.TX,dev.BUSY)!=(8,8,16,4096):
                raise ValueError('unsupported I2C status layout')
            if cls is CameraIsp and (dev.IRQ_ENABLE,dev.IRQ_STATUS)!=(12,16):
                raise ValueError('unsupported ISP layout')
            method=adapter.__get__(dev,cls)
            dev.irq_pending=method
            installed.append((dev,method))
        controller._irq_checks=None
        yield tuple(type(dev).__name__ for dev,_ in installed)
    finally:
        replaced=False
        for dev,method in reversed(installed):
            if vars(dev).get('irq_pending') is method:
                del dev.irq_pending
            else:
                replaced=True
        controller._irq_checks=None
        if replaced:
            raise RuntimeError('IRQ source changed while active')
