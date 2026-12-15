"""Read-only isolated virtual MICOM mute behavior; no WinCE or USB."""
import argparse,hashlib,json,sys
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);a=p.parse_args();f=a.repo/'tools/gd13my_mmio.py';h=hashlib.sha256(f.read_bytes()).hexdigest();assert h=='d9cd49194b27345efca14feb2a203d2c436aad2bb8ca3f107e4ba9cd4f072476'
sys.path.insert(0,str(a.repo/'tools'));from gd13my_mmio import MicomCdp,OmapUart
u=OmapUart();m=MicomCdp(u);assert not m.media_muted
m.audio_request(0xa2,(0xff,));after=bytes(u.input);unchanged=m.media_muted
assert not after and not unchanged
m.set_media_muted(True);panel=bytes(u.input);assert m.media_muted and panel==bytes.fromhex('16 00 d0 02 b2 00 60')
print(json.dumps({'model_sha256':h,'scope':'in-memory MICOM object; A2 direct command not simulated and no real device', 'a2_toggle_reply_bytes':len(after),'muted_after_a2':unchanged,'panel_set_muted':m.media_muted,'panel_wire':panel.hex(' ')},indent=2))
