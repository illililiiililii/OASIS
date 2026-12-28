"""Capture a white-listed camera run with optional in-process host sampling."""
from check89_live import ROOT,sys,json
from check89_sync import main as trial, PROFILES
from oasis89_stack import Observer


def main(profile):
    if not __debug__ or profile not in PROFILES:
        raise ValueError('pinned PC tests only')
    tag='compare89sync'+profile
    work=ROOT/tag
    if work.resolve()!=work or work.exists():
        raise ValueError('fresh directory required')
    with Observer() as obs:
        trial(profile)
    result=obs.report()
    with (work/'host89.json').open('x',encoding='utf8') as out:
        json.dump(result,out,indent=2)
    print(result['observations'],result['sampler_cpu_ns'],result['modules'][:5],flush=True)


if __name__=='__main__':main(*sys.argv[1:])
