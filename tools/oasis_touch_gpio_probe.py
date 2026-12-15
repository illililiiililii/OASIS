"""OASIS isolated touch controller test: no guest, UI, USB, phone or device."""
import argparse,hashlib,json,sys
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);a=p.parse_args()
f=a.repo/'tools/gd13my_mmio.py';h=hashlib.sha256(f.read_bytes()).hexdigest();assert h=='d9cd49194b27345efca14feb2a203d2c436aad2bb8ca3f107e4ba9cd4f072476'
sys.path.insert(0,str(a.repo/'tools'));from gd13my_mmio import TouchController

def sequence(n):
 t=TouchController();t.gpio.write(0x64,4,t.PIN);t.gpio.write(0x4c,4,t.PIN)
 rows=[]
 for down in [True]*n+[False]:
  t.submit(345,156,down);before=t.gpio.irq_pending();low=not bool(t.gpio.read(0x38,4)&t.PIN)
  t.gpio.write(0x18,4,t.PIN);word=t.transfer(0x80000000)
  rows.append({'submitted_down':down,'gpio_irq':before,'pin_low_before_transfer':low,'pin_high_after_transfer':bool(t.gpio.read(0x38,4)&t.PIN),'reply':hex(word)})
 assert all(x['gpio_irq'] and x['pin_low_before_transfer'] and x['pin_high_after_transfer'] for x in rows)
 return rows
one=sequence(1);six=sequence(6)
# Probe the controller contract when its caller submits before previous SPI consumption.
t=TouchController();t.submit(345,156,True);first=t.pending;t.submit(345,156,False);second=t.pending;actual=t.transfer(0x80000000)
assert first!=second and actual==second and t.consumed==1
print(json.dumps({'model_sha256':h,'scope':'standalone controller only; no WinCE touch driver, no claim about AAP events', 'single_down_then_up':one,'six_down_then_up':six,'overlap_without_spi_transfer':{'first':hex(first),'second':hex(second),'returned':hex(actual),'consumed':t.consumed}},indent=2))
