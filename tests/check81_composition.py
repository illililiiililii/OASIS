"""Validate measured stock row identity and the actual guarded ARM branch."""
from pathlib import Path
from oasis79_order import read
from oasis80_composition import report

SOURCE='e1112dd4a4768bce1ec95fac052b05944fd448ed57fd9ca6678e1ace4879d02c'
PRIOR='e2b27151ff1a2d5dd41fbd24941a97a8508b92671af3083e16fa841b477a7dd4'


def validate_rows(sample):
    if (sample['counts'] != dict(rows=480, transparent=360777, key_0xf818=480,
                                caller_0xc08e8624=480, **{'step_1600_-1600':479})
            or sample['hashes']!=[SOURCE,PRIOR,SOURCE]):
        raise ValueError('full background equivalence not proven')


def validate_app(folder):
    result=report(folder)
    if result['failures']:
        raise ValueError(result['failures'])
    from PIL import Image
    from check79_media import resource,stock_data
    _,mask=resource(stock_data()[1])
    with Image.open(folder/'before16.png') as image:
        pixels=image.convert('RGB').tobytes()
        if image.size!=(800,480) or any(pixels[i:i+3]!=rgb for i,rgb in mask):
            raise ValueError('OEM warning or lines changed')
    g,_,_=read(folder)
    layers=[row for row in g if row['kind']=='layer80']
    pcs=[x['pc'] for x in layers]
    branch=[x for x in g if x['kind']=='branch81']
    if (len(branch)!=1 or branch[0]['selected'] is not True or
            '0x78290' in pcs or '0x7f014' in pcs or
            pcs[:4]!=['0x7f05c','0x780e0','0x780e4','0x78db8'] or
            layers[2]['args'][0]!=1 or not
            branch[0]['tick']<=layers[0]['tick']<=layers[1]['tick']<layers[2]['tick']<=layers[3]['tick']):
        raise ValueError('missing stock copy or cleanup')
    return dict(copy_ticks=layers[2]['tick']-layers[1]['tick'],**result)


if __name__=='__main__':
    import json,sys
    stock,app=map(Path,sys.argv[1:])
    (sample,)=[x for x in read(stock)[0] if x['kind']=='rows81']
    validate_rows(sample)
    print(json.dumps(validate_app(app),indent=2))
