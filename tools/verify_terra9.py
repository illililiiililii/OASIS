"""Use Terra's exact synthetic fixtures with the local auditor, without checking out its branch."""
import json
from pathlib import Path
from subprocess import check_output
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SOURCE = '9a2fe59:tools/validate_fat_whole.py'
PIN = 'baa9f1617f00738839dcd4df185c9ecae854b2e4'
ERRORS = {'extra_cluster':'length mismatch', 'cycle':'cyclic raw DiskA cluster ',
          'outside_fat':'cluster 16777214', 'fat_mirror_disagreement':'mirrors disagree',
          'source_changed_after_snapshot':'changed after snapshot'}


def main():
    git = ['git','-C',str(ROOT)]
    if check_output(git+['rev-parse',SOURCE]).decode().strip()!=PIN:
        raise ValueError('Different Terra harness')
    source = check_output(git+['cat-file','blob',PIN]).decode()
    # Only change the module under test, never the synthetic mutations.
    start = source.index('    source = subprocess.check_output')
    end = source.index('    from pyfatfs.PyFat import',start)
    code = compile(source[:start]+'    import audit_gd13my_oem_app as audit\n'+source[end:],SOURCE,'exec')
    with TemporaryDirectory() as directory:
        for mode in ('base','av'):
            path = Path(directory)/(mode+'.json')
            argv = [SOURCE,'--astra-repo',str(ROOT),'--output',str(path)]
            if mode=='av':
                argv.append('--av-resource')
            with patch.object(sys,'argv',argv):
                exec(code,{'__name__':'__main__'})
            cases = json.loads(path.read_bytes())['cases']
            results = {row['case']:row for row in cases}
            if len(cases)!=6 or results.keys()!=set(ERRORS)|{'normal'} or not results['normal']['accepted']:
                raise ValueError(results)
            for key,message in ERRORS.items():
                row = results[key]
                if row['accepted'] or not row['error'].startswith('ValueError:') or message not in row['error']:
                    raise ValueError(row)
            print(mode,'normal accepted and five intended refusals verified')


if __name__=='__main__':
    main()
