"""Opt-in host optimization for the plain OMAP3 register banks, never their service timers."""
from struct import Struct
from gd13my_camera import CameraIsp
from gd13my_mmio import I2cBus, ReadOnlyHsMmc, OmapIntc

_card=Struct('<III').unpack_from
_video=Struct('<II').unpack_from


def card_irq(bank):
    # STAT, IE, ISE. The data FIFO lives at 0x120, outside the sampled words.
    status,enabled,routed=_card(bank.data,0x130)
    return bool(status & enabled & routed)


def camera_irq(bank):
    enabled,status=_video(bank.data,0xc)
    return bool(status & enabled)


def i2c_irq(bank):
    # STAT[4:0]. BUSY is bit 12. Neither status read consumes a byte.
    data=bank.data
    bits=data[8]
    if bank.remaining:
        bits|=16 if bank.transmit else 8
    return bool(bits & data[4] & 31)


def attach(controller):
    """Instance-local only. Retain hardware order and GPTIMER, DMA and MUSB callbacks."""
    if type(controller) is not OmapIntc or controller.active is not None:
        raise ValueError('idle stock INTC required')
    table={CameraIsp:camera_irq,ReadOnlyHsMmc:card_irq,I2cBus:i2c_irq}
    selected=[]
    for irq,bank in controller.sources.items():
        fn=table.get(type(bank))
        if fn is None:continue
        if any(k in vars(bank) for k in ('read','irq_pending')):
            raise ValueError('instrumented bank must keep its observers')
        selected.append((irq,bank,fn))
    for _,bank,fn in selected:
        bank.irq_pending=fn.__get__(bank)
    controller._irq_checks=None
    return [irq for irq,_,_ in selected]
