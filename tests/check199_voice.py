"""Closed BT selection with guidance over USB, RAM only, no phone."""
from hashlib import sha256
import sys
from check89_guest import main
from check89_renderer import FOOTER
from check199_profile import tag_for,ExternalHome,ROOT


if __name__=='__main__':
    profile,n=sys.argv[1:]
    tag=tag_for(profile,n)
    target,pin,_=FOOTER
    assert sha256(target.read_bytes()).hexdigest()==pin and not (ROOT/tag).exists()
    main(tag,'retire','stages',guest=ExternalHome,home=True,renderer=64,
         route170=True,voice199=profile)
