"""Test whether the complete enhanced media fits ahead of the first wrap. RAM only."""
import json
import sys
from check_a011_shrink import load,control,compact,screen,PIN
from check_a011_cursor_order import TARGET


def main():
    if not __debug__ or sys.argv[1:]:raise ValueError('fixed allocation evidence only')
    d=load()
    matched=control(d)
    (lo,hi),=d['original'][0]
    start=lo
    for name in d['order']:
        if name==TARGET:break
        start+=d['up'][name]
    bound=hi-start
    samples=[]
    fit=None
    for candidate in compact((120,200,320,480,550)):
        samples.append([len(candidate['records']),candidate['clusters']])
        if candidate['clusters']<=bound:
            fit=candidate
            break
    if fit:
        fit['prediction']=screen(d,fit['clusters'])
    return dict(physical=False,installed=False,release=False,pools=PIN,matched=matched,
                control=d['version'],before_wrap=bound,samples=samples,first_fit=fit,
                unchanged_prefix=86,decoded_equal=675,assumption='fitted high sectors, not a device result')


if __name__=='__main__':print(json.dumps(main(),indent=2))
