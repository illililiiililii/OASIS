"""Local aggregates from completed tests only. Never publish device or media content."""
import ast
import json
from pathlib import Path
from oasis55_review import review

ROOT = Path(__file__).resolve().parents[2]/"Workspace"
RUN = ROOT/"astra56"


def phone(name):
    lines=(RUN/(name+".log")).read_text(encoding="utf8").splitlines()
    assert lines[-1]=="final True True True True"
    def values(prefix):
        return ast.literal_eval(next(row[len(prefix):] for row in reversed(lines) if row.startswith(prefix)))
    stats=values("AAP counters ")["counts"]
    events=values("timeline50 ")
    startup=values("startup54 au,pending,mask,tick,wave,ack ")
    assert len(events)<4096 and len(startup)==12 and not any(row.startswith("idle54") for row in lines)
    first,second=[r for r in events if r[2:5]==[1,4,0] and r[9] in (32,352)]
    grants=[r for r in events if r[2:5]==[2,3,32776]]
    stops=[r for r in events if r[2:5]==[1,3,32770]]
    goodbye,reply=[r for r in events if r[2:5] in ([2,0,15],[1,0,16])]
    commands=[(row.split()[1],int(row.split()[2])) for row in lines if row.startswith('operator ')]
    taps=[t for op,t in commands if op=="tap"]
    assert len(taps)==3 and taps[-1]<stops[-1][1]<goodbye[1]<reply[1]
    assert stats["lc_rejoin"]==1 and stats["lc_unload"]==1 and stats["lc_residual"]==0
    assert stats["music_start"]==1 and stats["touch_down"]==stats["touch_up"]==3
    radio,nav=[t for op,t in commands if op in ("radio","nav")]
    route=[[e[1],e[5]] for e in grants if radio<e[1]<nav]
    assert [v for t,v in route]==[2,1,2]
    trace=[row for row in lines if row.startswith("exit55 ")]
    if name!="owner54":
        assert {row.rsplit(" ",1)[0] for row in trace}=={"exit55 transport 2","exit55 ui stop","exit55 ui signal"}
    return dict(initial_pending_max=max(r[1] for r in startup),
        music_32_352=dict(guest_ticks=second[1]-first[1],host_ms=second[0]-first[0],video_delta=second[8]-first[8]),
        counts={k:stats[k] for k in ("video_data","video_start","video_stop","music_start","music_data","music_ack_sent","lc_frames","lc_rejoin","lc_max_ms","lc_heap","lc_unload","lc_residual","wave_nonzero")},
        fm_grants=route,exit_tap=taps[-1],stop=stops[-1][1],goodbye=goodbye[1],reply=reply[1],
        reply_host_ms=reply[0]-goodbye[0],trace=trace)


if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    result={n:phone(n) for n in ("owner54","trace55","resume55")}
    for tag in ("stock56","a00956","latest56"):
        folder=RUN/tag
        if not folder.exists() and tag=="stock56":folder=ROOT/"astra54"/tag
        result[tag]=review(folder)
        assert len(result[tag]["pending_at_clear"])==3
        assert all(call["route56"]==96 for call in result[tag]["pending_at_clear"])
    print(json.dumps(result,indent=2))
