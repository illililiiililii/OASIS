"""Optional native IRQ predicates for isolated PC comparisons only."""
from contextlib import contextmanager
from functools import partial
from hashlib import sha256
from importlib.util import module_from_spec,spec_from_file_location
from pathlib import Path
import sys
from threading import get_ident

from gd13my_camera import CameraIsp
from gd13my_mmio import (EmptyMcSpi,I2cBus,OmapIntc,OmapGpio,OmapUart,
                         OmapSdMa,ReadOnlyHsMmc,SdMaIrq)
from gd13my_musb import HostMusb


UNIT=Path(__file__).resolve().parents[2]/'Workspace/astra92/pins2/pins92.pyd'
EXT='093825848876317037470a11843d0f566dad195114117a9e1a9492aae4ecb20e'
TYPES={EmptyMcSpi:1,CameraIsp:2,ReadOnlyHsMmc:3,SdMaIrq:4,
       HostMusb:8,I2cBus:10,OmapUart:11,OmapGpio:12}
DEFAULTS={cls:(cls.irq_pending,getattr(cls,'read',None)) for cls in TYPES}
UART_ID=OmapUart.interrupt_id
USB_DMA=HostMusb.dma_irq_pending


def load():
    if (not __debug__ or sys.platform!='win32' or sys.version_info[:2]!=(3,15)
            or not sys._is_gil_enabled() or UNIT.resolve()!=UNIT
            or sha256(UNIT.read_bytes()).hexdigest()!=EXT):
        raise ValueError('reviewed local IRQ module required')
    spec=spec_from_file_location('pins92',UNIT)
    module=module_from_spec(spec)
    spec.loader.exec_module(module)
    names=tuple(map(sys.intern,('data','remaining','transmit','input','tx_empty','attached_pins','inputs')))
    return partial(module.scan,names)


def source(handler):
    owner=getattr(handler,'__self__',None)
    cls=type(owner)
    fn=getattr(handler,'__func__',None)
    if cls is HostMusb and fn is USB_DMA and 'dma_irq_pending' not in vars(owner):
        return 9,owner
    if (cls not in TYPES or 'irq_pending' in vars(owner) or 'read' in vars(owner)
            or (fn,getattr(cls,'read',None))!=DEFAULTS[cls]):
        return 0,handler
    if cls is HostMusb and not owner.packed_irq89:
        return 0,handler
    if cls is SdMaIrq:
        if type(owner.dma) is not OmapSdMa or type(owner.line) is not int or not 0<=owner.line<4:
            return 0,handler
        return 4+owner.line,owner.dma
    if cls is CameraIsp and (owner.IRQ_ENABLE,owner.IRQ_STATUS)!=(12,16):
        return 0,handler
    if cls is I2cBus and (owner.STAT,owner.RX,owner.TX,owner.BUSY)!=(8,8,16,4096):
        return 0,handler
    if cls is OmapUart and ('interrupt_id' in vars(owner) or cls.interrupt_id is not UART_ID):
        return 0,handler
    return TYPES[cls],owner


@contextmanager
def native(controller):
    """Use the original route table and invalidation, with no cache of live values."""
    if (type(controller) is not OmapIntc or 'pending' in vars(controller)
            or type(controller.sources) is not dict):
        raise ValueError('plain OMAP controller required')
    scanner=load()
    owner=get_ident()
    original=controller.pending
    seen=plan=None
    closed=False

    def pending():
        nonlocal seen,plan
        if closed or get_ident()!=owner:
            raise RuntimeError('IRQ traversal outside owner')
        table=controller._irq_checks
        if table is None:
            # Build the exact reference route table and perform this poll once.
            seen=plan=None
            return original()
        if table is not seen:
            plan=tuple((irq,routed,*source(handler)) for irq,handler,routed in table)
            seen=table
        return scanner(plan)

    controller.pending=pending
    try:
        yield pending
    finally:
        closed=True
        seen=plan=None
        if controller.pending is not pending:
            raise RuntimeError('IRQ traversal was replaced')
        del controller.pending
