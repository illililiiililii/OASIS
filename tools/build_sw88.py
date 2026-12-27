"""PC-only SW image, with the blocked DSP adapter and offline trust."""
from pathlib import Path
import build_ff10 as b
b.OUT=Path('../Workspace/astra88/sw3').resolve()
assert not b.OUT.exists()
b.compile_test('stream23',strict57=Path('../Workspace/astra41/offline.json'),fusion58=True,trace58=True,reclaim59=True,prompt59=True,status61=True,observe61=True,stage64='late71',route77=True,lc78=True,prefix81=True,borrow83=True,transition83=True,route62=True,borrow85=True,poll86=True,setup86=True,fence87=True,open87=True,sw88=True)
