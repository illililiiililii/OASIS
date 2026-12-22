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
    exchanges=[r for r in events if r[2:5] in ([2,0,15],[1,0,16])]
    commands=[(row.split()[1],int(row.split()[2])) for row in lines if row.startswith('operator ')]
    taps=[t for op,t in commands if op=="tap"]
    runs=3 if name in ("claim56","retire56") else 1
    assert len(taps)==(4 if runs==3 else 3) and taps[-1]<stops[-1][1]
    tail=[(e[1],e[2],e[4]) for e in events if e[1]>stops[-1][1] and e[3]==4 and (e[2]==10 or (e[2]==1 and e[4] in (32769,32770)))]
    if name=="claim56":
        assert not exchanges and [v[1:] for v in tail]==[(1,32770),(1,32769),(10,1)],tail
    else:
        goodbye,reply=exchanges
        assert stops[-1][1]<goodbye[1]<reply[1]
    assert stats["lc_rejoin"]==len(taps)-2 and stats["lc_unload"]==1 and stats["lc_residual"]==0
    assert stats["music_start"]==(2 if name=="claim56" else 1) and stats["touch_down"]==stats["touch_up"]==len(taps)
    fm=[t for op,t in commands if op=="radio"]
    returns=[t for op,t in commands if op=="nav"]
    assert len(fm)==len(returns)==runs
    cycles=[]
    for radio,nav in zip(fm,returns):
        route=[[e[1],e[5]] for e in grants if radio<e[1]<nav]
        expected=[2] if runs==3 else [2,1,2]
        assert [v for t,v in route]==expected,route
        start=next(e[1] for e in events if e[1]>nav and e[2:5]==[1,3,32769])
        picture=next(e[1] for e in events if e[1]>start and e[2:5]==[1,3,0])
        between=[e[4] for e in events if radio<e[1]<nav and e[2:4]==[1,3] and e[4] in (32769,32770)]
        assert between==([32770] if runs==3 else [32770,32769,32770]),between
        cycles.append(dict(radio=radio,grants=route,commands=between,nav=nav,start=start,data=picture))
    trace=[row for row in lines if row.startswith("exit55 ")]
    if name in ("trace55","resume55","retire56"):
        assert {row.rsplit(" ",1)[0] for row in trace}=={"exit55 transport 2","exit55 ui stop","exit55 ui signal"}
    assert stats["video_ack_sent"]==stats["video_data"]
    assert stats.get("lc_congestion_loss",0)==0
    rear=[int(row.split()[-1]) for row in lines if row.startswith("rear ")]
    clear=[int(row.split()[-1]) for row in lines if row.startswith("clear ")]
    assert len(rear)==len(clear)==2 and rear[0]<clear[0]<fm[0]<rear[1]<clear[1]<returns[0]
    assert any(clear[0]<e[1]<fm[0] and e[2:5]==[1,3,0] for e in events)
    assert len(grants)>0 and grants[-1][5]==2 and taps[-1]<grants[-1][1]<stops[-1][1]
    late_video=[e for e in events if grants[-1][1]<e[1]<stops[-1][1] and e[2:5]==[1,3,0]]
    return dict(last_native=grants[-1][1],late_video_count=len(late_video),late_retired=stats.get("lc_late_retired",0),
        video_ack=stats['video_ack_sent'],rear=rear,clear=clear,initial_pending_max=max(r[1] for r in startup),
        music_32_352=dict(guest_ticks=second[1]-first[1],host_ms=second[0]-first[0],video_delta=second[8]-first[8]),
        counts={k:stats[k] for k in ("video_data","video_start","video_stop","music_start","music_data","music_ack_sent","lc_frames","lc_rejoin","lc_max_ms","lc_heap","lc_unload","lc_residual","wave_nonzero")},
        fm=cycles,exit_tap=taps[-1],stop=stops[-1][1],goodbye=exchanges[0][1] if exchanges else None,reply=exchanges[1][1] if exchanges else None,
        reply_host_ms=reply[0]-goodbye[0] if exchanges else None,trace=trace,tail=tail)


if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    result={n:phone(n) for n in ("owner54","trace55","resume55","claim56","retire56")}
    for tag in ("stock56","a00956","latest56"):
        folder=RUN/tag
        if not folder.exists() and tag=="stock56":folder=ROOT/"astra54"/tag
        result[tag]=review(folder)
        assert len(result[tag]["pending_at_clear"])==3
        assert all(call["route56"]==96 for call in result[tag]["pending_at_clear"])
    print(json.dumps(result,indent=2))
