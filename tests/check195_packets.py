"""Exercise framing and partial tails independently from the two long reproductions."""
import json
from check193_long import run,check


def matrix(*args):
    rows=[]
    for n,count in ((640,8),(1280,6),(1536,5),(2048,5),(2048,6),(2048,7),(2048,8),(2048,9)):
        row=run(*args,[n]*count,n=36)
        rows.append({k:v for k,v in row.items() if k not in ('differences','first_bytes','submitted')})
    return rows


if __name__=='__main__':
    result=check(matrix,split=True,idle=True)
    print(json.dumps(result,indent=2))
    assert all(x['complete'] for x in result['session'])
