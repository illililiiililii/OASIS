"""OASIS offline MMIO contract probes; no WinCE/DSP instance is launched."""
import argparse, hashlib, json, sys
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('--astra',type=Path,required=True)
a=p.parse_args()
expected='d9cd49194b27345efca14feb2a203d2c436aad2bb8ca3f107e4ba9cd4f072476'
assert hashlib.sha256((a.astra/'tools/gd13my_mmio.py').read_bytes()).hexdigest()==expected
sys.path.insert(0,str(a.astra/'tools'))
from gd13my_mmio import boot_devices,DebugUart,ResetBank

dev=boot_devices(DebugUart(),timer_irq=True)
mail=dev[0x48094000][1]
mmu=dev[0x5d000000][1]
assert type(mail) is ResetBank and type(mmu) is ResetBank
# Register reads reflect the most recent store; there is no device-side consumer.
mail.write(0x40,4,0x12345678)
mail.write(0x40,4,0x9abcdef0)
assert [mail.read(0x40,4),mail.read(0x40,4)]==[0x9abcdef0]*2
assert not hasattr(mail,'irq_pending') and not hasattr(mmu,'irq_pending')
mail.write(0x10,4,2)
assert mail.read(0x14,4)==1 and mail.read(0x40,4)==0
print(json.dumps({'device_types':{'mailbox':type(mail).__name__,'iva2_mmu':type(mmu).__name__},'stored_word_reads':['0x9abcdef0','0x9abcdef0'],'soft_reset_status':mail.read(0x14,4),'irq_methods':False,'scope':'class-level contract only; no boot, hardware or DSP execution','mmio_sha256':hashlib.sha256((a.astra/'tools/gd13my_mmio.py').read_bytes()).hexdigest()},indent=2))
