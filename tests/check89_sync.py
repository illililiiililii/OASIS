"""PC-only, fixed consent input for the existing camera/boot cases."""
from check89_live import run,sys,A011_SCENARIOS

PROFILES={'Restore90':('normalselect89','restore90','20','path'),
          'FirstRestore90':('normalfirst89','restore90','20','path'),
          'Hold':('enhanced','boot','20','gc'),
          'Path':('enhanced','boot','20','path'),
          'Stock':('stock','original','20','path'),
          'Basic':('factory89','original','20','path'),
          'Select':('select89','original','20','path'),
          'Undo':('normalselect89','original','20','path'),
          'First':('first89','original','20','path'),
          'FirstUndo':('normalfirst89','original','20','path'),
          'Select26':('select89','original','26','path'),
          'First26':('first89','original','26','path'),
          'Reference':('enhanced','boot','20','path'),
          'Grouped':('enhanced','boot','20','path'),
          'Scalars':('enhanced','boot','20','path'),
          'Writes':('enhanced','boot','20','path'),
          'Registers':('enhanced','boot','20','path'),
          'Serial':('enhanced','boot','20','path'),
          'SerialCells':('enhanced','boot','20','path'),
          'Cadence':('enhanced','boot','20','path'),
          'CadenceFast':('enhanced','boot','20','path'),
          'Publish':('enhanced','boot','20','path'),
          'PublishFast':('enhanced','boot','20','path'),
          'Tail':('enhanced','boot','20','path'),
          'RepeatFast':('enhanced','boot','20','path'),
          'CacheOnly':('enhanced','boot','20','path'),
          'RepeatPlain':('enhanced','boot','20','path'),
          'Tables':('enhanced','boot','20','path')}

# Same RAM-only binaries. Repeat at the established 26M input phase
# independently of the result at 20M, including any early failure.
PAINT={name+suffix:(when,direct)
       for suffix,when in (('','20'),('26','26'))
       for name,direct in (('PaintControl',False),('PaintDirect',True))}
for key,(when,_) in PAINT.items():PROFILES[key]=('select89','original',when,'path')

# Same .061 enhanced source and cluster layout, with PC52 on both sides.
# These runs do not enrol a phone or write the persistent user disk.
STATUS93={'Screen93'+label+at:('enhanced',mode,at,'path')
          for label,mode in (('Base','original'),('Early','hot'),('Boot','boot'))
          for at in ('20','26')}
# Separate PC52 desktop timeline. Do not retime the stock-contact trials.
DESKTOP93={'Desktop93'+label+'26':STATUS93['Screen93'+label+'26']
           for label in ('Base','Early','Boot')}
DESKTOP93['Desktop95Media26']=('enhanced','media95','26','path')
# A separate, earlier gear request. Keep the original 26M trial intact.
DESKTOP93['Desktop93Base20']=STATUS93['Screen93Base20']
DESKTOP93['Desktop95Media20']=('enhanced','media95','20','path')
STATUS93.update(DESKTOP93)
PROFILES.update(STATUS93)

# Same user contact and late reverse as PC52. These cold-boot controls must
# keep their original APP, never install the PC52 comparison overlay.
MATCH96={'Matched96'+label+'26':(profile,'original','26','path')
         for label,profile in (('Stock','stock'),('A010Base','base'),
                               ('A010Enhanced','enhanced'),('A010UndoBase','normalbase'),
                               ('A010UndoEnhanced','normalenhanced'),('Basic','factory89'),
                               ('Enhanced','select89'),('Restored','normalselect89'),
                               ('BasicRestored','normalfactory89'))}
# Separate RAM-only paired candidate. Identical A010 binaries and FAT chain.
MEDIA_CONTROL96='Matched96A010Media26'
MATCH96[MEDIA_CONTROL96]=('enhanced','media95','26','path')
# Original normal-menu rollback, single contiguous media file in private RAM.
LINEAR97='Matched97A010UndoLinear26'
MATCH96[LINEAR97]=('normalenhanced','linear','26','path')
MATCH96['Matched102A010UndoSecond26']=('rollback102','original','26','path')
# No experimental RAM placement. Bind every tag to its own revision's cold receipt.
A011_MATCH={'MatchedA011'+rev+label+'26':(prefix+profile,'original','26','path')
            for rev,prefix in A011_SCENARIOS
            for label,profile in (('Base','base'),('Enhanced','enhanced'),
                                  ('BaseUndo','base-undo'),('EnhancedUndo','enhanced-undo'))}
A011_REPEAT_REAR='MatchedA011R13EnhancedUndoRepeat26'
A011_MATCH[A011_REPEAT_REAR]=('a011r13-enhanced-repeat-undo','original','26','path')
R14_REPEAT_REAR='MatchedA011R14EnhancedUndoRepeat26'
A011_MATCH[R14_REPEAT_REAR]=('a011r14-enhanced-repeat-undo','original','26','path')
R14_REINSTALL='MatchedA011R14EnhancedReinstall26'
A011_MATCH[R14_REINSTALL]=('a011r14-enhanced-reinstall','original','26','path')
A011_MATCH['MatchedA011R15Enhanced26']=('a011r15-enhanced','original','26','path')
A011_MATCH['MatchedA011R15EnhancedUndo26']=('a011r15-enhanced-undo','original','26','path')
R15_REPEAT_REAR='MatchedA011R15EnhancedUndoRepeat26'
A011_MATCH[R15_REPEAT_REAR]=('a011r15-enhanced-repeat-undo','original','26','path')
A011_MATCH['MatchedA011R16Enhanced26']=('a011r16-enhanced','original','26','path')
A011_MATCH['MatchedA011R16EnhancedUndo26']=('a011r16-enhanced-undo','original','26','path')
A011_MATCH['MatchedA011R17Enhanced26']=('a011r17-enhanced','original','26','path')
A011_MATCH['MatchedA011R17EnhancedUndo26']=('a011r17-enhanced-undo','original','26','path')
RAM94='Ram94Persist26'
COW94={RAM94:('a011r15-enhanced','original','26','path')}
MATCH96.update(COW94)
MATCH96.update(A011_MATCH)
from check_a011_r14_tail_control import SPEC as RAM_TAIL14
MATCH96.update(RAM_TAIL14)
# A distinct earlier gear input. Never use these to satisfy a 26M observation.
EARLY13={'EarlierR13Stock20':('stock','original','20','path'),
         'EarlierR13Enhanced20':('a011r13-enhanced','original','20','path'),
         'EarlierR13Undo20':('a011r13-enhanced-undo','original','20','path'),
         'EarlierR14Enhanced20':('a011r14-enhanced','original','20','path'),
         'EarlierR14Undo20':('a011r14-enhanced-undo','original','20','path')}
MATCH96.update(EARLY13)
PROFILES.update(MATCH96)

# Separate fixture. Keep all previous consent trials and failures intact.
MATCHED=('Stock','Basic','Select','Undo','First','FirstUndo')
for key in MATCHED:PROFILES['Ref'+key]=PROFILES[key]


def contact(key):
    from check89_inputs import FACTORY_CONTACT,CONTACT,DESKTOP_CONTACT93
    if key not in PROFILES:raise ValueError('unknown trace')
    if key in DESKTOP93 or key in MATCH96:return DESKTOP_CONTACT93
    return FACTORY_CONTACT if key in {'Restore90','FirstRestore90',*PAINT,*STATUS93,*('Ref'+k for k in MATCHED)} else CONTACT


def main(name):
    if not __debug__ or name not in PROFILES:raise ValueError('unknown camera trial')
    profile,mode,when,panel=PROFILES[name]
    run(profile,mode,when,'trace','compare89sync'+name,panel,replay=True)


if __name__=='__main__':main(*sys.argv[1:])
