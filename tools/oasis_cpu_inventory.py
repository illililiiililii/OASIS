"""OASIS static emulator execution inventory, no Uc instance or devices."""
import argparse,ast,hashlib,json
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);a=p.parse_args()
files=['tools/emulate_gd13my.py','tools/gd13my_mmio.py','tools/view_gd13my.py']
result={}
for name in files:
 raw=(a.repo/name).read_bytes();tree=ast.parse(raw.decode('utf-8-sig'))
 calls=[]
 for n in ast.walk(tree):
  if not isinstance(n,ast.Call):continue
  if isinstance(n.func,ast.Name) and n.func.id=='Uc':calls.append({'line':n.lineno,'call':ast.unparse(n)})
  if isinstance(n.func,ast.Attribute) and n.func.attr=='emu_start':calls.append({'line':n.lineno,'call':ast.unparse(n)})
 item={'sha256':hashlib.sha256(raw).hexdigest(),'cpu_creation_and_start_calls':calls}
 if name.endswith('gd13my_mmio.py'):
  defs={n.name:n for n in tree.body if isinstance(n,ast.ClassDef)}
  for cls in ('RegisterBank','PowerRegisters','ClockManager','ResetBank'):
   obj=defs[cls];item[cls]={'bases':[ast.unparse(x) for x in obj.bases],'methods':[n.name for n in obj.body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))]}
  assert item['PowerRegisters']['bases']==['RegisterBank'] and 'write' not in item['PowerRegisters']['methods']
  bank=defs['RegisterBank'];w=next(x for x in bank.body if isinstance(x,ast.FunctionDef) and x.name=='write')
  item['RegisterBank']['write_body']=ast.unparse(w)
 result[name]=item
assert [x['call'] for x in result[files[0]]['cpu_creation_and_start_calls']]==['Uc(UC_ARCH_ARM, UC_MODE_ARM)','self.cpu.emu_start(entry, 0, timeout=remaining, count=instructions)']
assert not result[files[1]]['cpu_creation_and_start_calls'] and not result[files[2]]['cpu_creation_and_start_calls']
print(json.dumps({'scope':'AST inventory of three modules only; no import, guest or DSP execution','modules':result},indent=2))
