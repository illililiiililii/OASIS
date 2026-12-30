"""Build the PC-only SW image once. No implicit build or mutable path on import."""
from pathlib import Path
import build_ff10 as b


def main(*, _bench89=None, _flow89=None, _bt90=False, _idle90=False, _external91=False, _why92=False, _packed92=False, _prompt92=False, _carry93=False, _pressure94=False, _retry94=False, _ready95=False, _navi95=False, _prime95=False, _combined95=False, _ring95=False, _ahead96=False, _returned96=False, _drain96=False, _route96=False):
    if _route96 and not _drain96:
        raise ValueError('isolated route observation requires drain profile')
    if _drain96 and not _returned96:
        raise ValueError('PC drain requires the returned-header trial')
    if _returned96 and not _ahead96:
        raise ValueError('PC returned headers require the ahead trial')
    if _ahead96 and not _ring95:
        raise ValueError('PC initial prompt requires ring ownership')
    if _ring95 and not _combined95:
        raise ValueError('PC52 ring trial requires the isolated combined comparison')
    if _combined95 and not _prime95:
        raise ValueError('PC52 combined focus requires the isolated priming trial')
    if _prime95 and not _navi95:
        raise ValueError('PC-only guidance staging requires navigation focus')
    if _navi95 and not _ready95:
        raise ValueError('PC-only navigation focus requires the bounded mixer')
    if _ready95 and not _retry94:
        raise ValueError('PC mixer readiness requires bounded WaveOut retry')
    if _retry94 and not _pressure94:
        raise ValueError('WaveOut retry requires the PC pressure trial')
    if _pressure94 and not _carry93:
        raise ValueError('bounded PC pressure trial requires the external guidance candidate')
    if _carry93 and not _prompt92:
        raise ValueError('PC guidance carry requires prompt trial')
    if _prompt92 and not _packed92:
        raise ValueError('isolated packed PC prompt trial only')
    if _packed92 and not _why92:
        raise ValueError('packed PC desktop requires the BT exit report and external route')
    if _why92 and not _external91:
        raise ValueError('exit report requires the independent PC BT trial')
    if _external91 and (not _bt90 or _idle90):
        raise ValueError('independent PC BT playback trial')
    if _idle90 and not _bt90:
        raise ValueError('idle90 requires the dual-route software desktop')
    repo=Path(__file__).resolve().parents[1]
    dest=b.WORK/'astra88/sw3' if _bench89 is None else _bench89.parent
    if _bt90:
        if _bench89 or _flow89:
            raise ValueError('separate enrolled software build')
        dest=b.WORK/('astra90/route96' if _route96 else 'astra90/drain96' if _drain96 else 'astra90/returned96' if _returned96 else 'astra90/ahead96' if _ahead96 else 'astra90/ring95' if _ring95 else 'astra90/combined95' if _combined95 else 'astra90/prime95' if _prime95 else 'astra90/navi95' if _navi95 else 'astra90/ready95' if _ready95 else 'astra90/retry94' if _retry94 else 'astra90/pressure94' if _pressure94 else 'astra90/carry93' if _carry93 else 'astra90/prompt92' if _prompt92 else 'astra90/packed92' if _packed92 else 'astra90/why92' if _why92 else 'astra90/external91' if _external91 else 'astra90/idle' if _idle90 else 'astra90/bt')
    offline=b.WORK/'astra41/offline.json'
    if (not __debug__ or repo!=Path.cwd() or dest.resolve()!=dest or (dest.exists() and _bench89 is None)
            or offline.resolve()!=offline or not offline.is_file()):
        raise ValueError('Require PC repository, local offline profile and a fresh sw3 output')
    previous=b.OUT
    try:
        b.OUT=dest
        b.compile_test('stream23',strict57=offline,fusion58=True,trace58=True,reclaim59=True,
                       prompt59=True,status61=True,observe61=True,stage64='late71',route77=True,
                       lc78=True,prefix81=True,borrow83=True,transition83=True,route62=True,idle62=_idle90,
                       borrow85=True,poll86=True,setup86=True,fence87=True,open87=True,sw88=True,_bench89=_bench89,_flow89=_flow89,_bt90=_bt90,_external91=_external91,_why92=_why92,_packed92=_packed92,_prompt92=_prompt92,_carry93=_carry93,_pressure94=_pressure94,_retry94=_retry94,_ready95=_ready95,_navi95=_navi95,_prime95=_prime95,_combined95=_combined95,_ring95=_ring95,_ahead96=_ahead96,_returned96=_returned96,_drain96=_drain96,_route96=_route96)
    finally:
        b.OUT=previous


if __name__=='__main__':
    main()
