"""Keep the unmodified first-eight camera gate for the extra ten DMB records."""
import json

from check94_camera import observe,complete


def measure():
    if not __debug__:
        raise RuntimeError('enable checks')
    base,a=observe('Base','original')
    early,b=observe('Early','hot')
    media,c=observe('Media','media95')
    assert all(base[k]==early[k]==media[k] for k in
               ('pins','runs','profile','files','preference','at','dispatcher'))
    assert base['layout_proof']['renderer']==early['layout_proof']['renderer']==media['layout_proof']['renderer']
    assert media['layout_proof']['sectors']==149463 and media['layout_proof']['untouched']==124
    assert a['record674']['sha256']==b['record674']['sha256']==c['record674']['sha256']
    for item in (a,b,c):
        assert complete(item['full']) and item['returned']
        item['black_before_first']=item['first_image']['seq']-1
        item['foreground_pixels']=item['full']['warning']+item['full']['guide']
        assert item['foreground_pixels']==23223
    return dict(desktop=[a,b,c],first_saved_ticks=a['first_image']['tick']-c['first_image']['tick'],
                full_saved_ticks=a['full']['tick']-c['full']['tick'],
                same_as_early={k:b['screenshots'][k]==c['screenshots'][k]for k in c['screenshots']},
                safe_first_eight=c['first8']=='pass')


if __name__=='__main__':
    print(json.dumps(measure(),indent=2,allow_nan=False))
