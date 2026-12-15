"""Drive virtual MICOM object only: ACC_ON and a synthetic radio key release."""
import argparse,hashlib,json,sys
from pathlib import Path
from types import SimpleNamespace
p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);a=p.parse_args()
path=a.repo/'tools/gd13my_mmio.py';sha=hashlib.sha256(path.read_bytes()).hexdigest()
assert sha=='d9cd49194b27345efca14feb2a203d2c436aad2bb8ca3f107e4ba9cd4f072476'
sys.path.insert(0,str(a.repo/'tools'))
from gd13my_mmio import OmapUart,MicomCdp
uart=OmapUart();radio=SimpleNamespace(band=0x81,selected=False);m=MicomCdp(uart,radio=radio)
assert not uart.input and not m.held_sources
# Existing model's own valid CDP request framing, not a WinCE/device request.
request=bytes.fromhex('16 00 e0 01 02 e3')
for byte in request:m.receive(byte)
startup=bytes(uart.input);assert startup==bytes.fromhex('16 00 06 06 16 00 e0 02 1a 03 fb 16 01 e0 05 14 00 00 00 00 f0')
uart.input.clear();assert m.panel_source('radio',True)==()
payloads=m.panel_source('radio',False)
assert payloads==(bytes.fromhex('e0 02 14 81'),bytes.fromhex('e0 02 1b 03')) and radio.selected
print(json.dumps({'source_sha256':sha,'scope':'local Python MICOM model only; no WinCE UART or physical input','acc_request_frame':request.hex(' '),'acc_reply_frames_including_ack':startup.hex(' '),'radio_press_emissions':0,'radio_release_payloads':[x.hex(' ') for x in payloads],'radio_release_wire':bytes(uart.input).hex(' ')},indent=2))
