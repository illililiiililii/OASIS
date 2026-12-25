"""Offline .061 factory hive examination. Follow key/value chains, not string hits."""
from hashlib import sha256
import json
from pathlib import Path
from struct import unpack_from

ROM='272b17f49f8c3dd9854755b25a7e6f0173bffb9b53798126c1ecb3f025f7c91e'
HIVE='fa0fa372f28d6a35bcc02b439e8b5c355f1fbe8ba182bb59d30c8d75097b038e'


def factory(root):
    from verify_gd13my_cam13 import inspect_rom,read_members
    from phase1_rom import expand
    members=read_members((root/'BSP.hdr').read_bytes(),(root/'BSP.spd.000').read_bytes())
    kernel,=(raw for _,_,raw,e,_ in members if e['name']=='kernel')
    if sha256(kernel).hexdigest()!=ROM:raise ValueError('kernel')
    rom,reader=inspect_rom(kernel,include_reader=True)
    r,=(x for x in rom['contents'] if x['name']=='default.hv')
    data,_=reader(r['stored_va'],r['packed'])
    return expand(data,r['unpacked']) if r['packed']!=r['unpacked'] else data


def inventory(data, *, include_usb_tree=False):
    if sha256(data).hexdigest()!=HIVE:raise ValueError('factory hive mismatch')
    # Only the fixed .061 hive layout and the Drivers subtree are supported.
    objects={}
    for i in range(0,len(data)-28,4):
        flags,reserved,key=unpack_from('<3I',data,i)
        if reserved or not 0<key<4096 or flags>>28 not in (12,13):continue
        if not 12<=flags&0xfffffff<=4096:continue
        if key in objects:raise ValueError('ambiguous object')
        objects[key]=i

    def chain(ref,tag):
        seen=set()
        while ref:
            if ref>>16!=0x2000 or ref in seen:raise ValueError('bad link')
            seen.add(ref)
            i=objects[ref&65535]
            if data[i+3]>>4!=tag:raise ValueError('wrong object type')
            yield i
            ref=unpack_from('<I',data,i+12)[0]

    def keyname(i):
        n=unpack_from('<I',data,i+24)[0]
        return data[i+28:i+28+2*n].decode('utf-16le')

    def values(path):
        i=objects[0x71f]
        if keyname(i)!='Drivers':raise ValueError('Drivers')
        for name in path.split('/'):
            child=unpack_from('<I',data,i+16)[0]
            i,=(j for j in chain(child,12) if keyname(j)==name)
        attrs={}
        for j in chain(unpack_from('<I',data,i+20)[0],13):
            kind,size,n=unpack_from('<3H',data,j+16)
            start=j+22+2*n
            name=data[j+22:start].decode('utf-16le')
            if include_usb_tree and name.lower()=='dll':
                name='Dll'
            if name not in ('DefaultClientDriver','Dll','Prefix','DeviceName','FriendlyName',
                            'InterfaceProtocol','InterfaceSubClass','idProduct','idVendor',
                            'InitialRole','EndpointCount','SupportedSpeeds'):continue
            raw=data[start:start+size]
            if name in attrs:raise ValueError('duplicate')
            if kind==4 and size==4:attrs[name]=int.from_bytes(raw,'little')
            elif kind==1 and raw.endswith(bytes(2)):attrs[name]=raw[:-2].decode('utf-16le')
            else:raise ValueError('unexpected value type')
        return attrs

    fn='USB/FunctionDrivers'
    drivers=[fn,*(fn+'/'+s for s in ('Serial_Class','USBSER_Class','RNDIS')),
             'BuiltIn/PDCI','BuiltIn/MUSBOTG','BuiltIn/MUSBOTG/HCD','BuiltIn/MUSBOTG/USBFN']
    if include_usb_tree:
        # Scope deliberately limited to the immutable factory USB registration.
        seen=set()
        def descend(i,path):
            if i in seen or len(seen)>=512:
                raise ValueError('unexpected USB tree')
            seen.add(i)
            if path not in drivers:
                drivers.append(path)
            for child in chain(unpack_from('<I',data,i+16)[0],12):
                descend(child,path+'/'+keyname(child))
        usb,=(i for i in chain(unpack_from('<I',data,objects[0x71f]+16)[0],12)
              if keyname(i)=='USB')
        descend(usb,'USB')
    return {k:values(k) for k in drivers}


if __name__=='__main__':
    from argparse import ArgumentParser
    ap=ArgumentParser()
    ap.add_argument('root',type=Path)
    ap.add_argument('--usb-tree',action='store_true')
    args=ap.parse_args()
    print(json.dumps(inventory(factory(args.root),include_usb_tree=args.usb_tree),indent=2))
