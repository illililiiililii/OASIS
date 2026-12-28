"""Same asset and DIB failure on original, equal-size theme and native compressed theme."""
from check89_loader import Reader,build,resources,PACK,sha256,DOC,json
from check89_artsize import pair


def compare():
    files,theme,packed,edits=build()
    assert __debug__ and sha256(packed).hexdigest()==PACK
    reader=Reader(files)
    stock,_=pair()
    _,old=resources(stock)
    _,changed=resources(theme)
    ids=sorted(edits,key=lambda k:len(changed[k][1]))
    selected=sorted(set([ids[0],ids[len(ids)//2],ids[-1],177,178,674]))
    result={}
    for name,data,records in [('stock',stock,old),('theme',theme,changed),('packed',packed,changed)]:
        rows=[]
        for i in selected:
            loaded=reader.run(data,i,records[i])
            failed=reader.run(data,i,records[i],'gdi')
            assert loaded[0]==0 and loaded[2]==1 and failed[0]==failed[2]==0
            assert (loaded[1]==0)==(failed[1]==0)==(name=='packed' and i in edits)
            rows.append(dict(id=i,success=loaded,gdi_null=failed))
        result[name]=rows
    with (DOC/'oasis89/native89-fault.json').open('x',encoding='utf8',newline='\n') as f:
        json.dump(result,f,indent=2)
        f.write('\n')
    print('false success with null handle',len(selected),len(result))


if __name__=='__main__':compare()
