"""Read-only inventory of externally downloaded CERF sources; never execute them."""
import argparse
import hashlib
import json
import subprocess
from pathlib import Path


def git(root, *args):
    return subprocess.check_output(['git', '-C', str(root), *args], text=True, encoding='utf-8')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('engine', type=Path)
    parser.add_argument('core', type=Path)
    args = parser.parse_args()
    engine_rev = git(args.engine, 'rev-parse', 'HEAD').strip()
    core_rev = git(args.core, 'rev-parse', 'HEAD').strip()
    if engine_rev != '73ad69cb18714793f8d64694f6c41da86b2bda36' or core_rev != 'fc640837a26ff15ea94b284eaa71dc5e77e86540':
        raise ValueError('CERF source revisions differ from the inspected revisions')
    cmake = git(args.engine, 'show', 'HEAD:CMakeLists.txt')
    musb = git(args.core, 'show', 'HEAD:src/socs/omap3530/omap3530_musb.cpp')
    iva = git(args.core, 'show', 'HEAD:src/socs/omap3530/omap3530_prm_iva2.cpp')
    files = git(args.core, 'ls-tree', '-r', '--name-only', 'HEAD').splitlines()
    names = [x for x in files if any(term in x.lower() for term in ('c64x', 'c6x', 'iva2', 'mailbox'))]
    print(json.dumps({'engine_commit': engine_rev, 'core_commit': core_rev,
                      'source_sha256': {name: hashlib.sha256(value.encode()).hexdigest()
                                        for name, value in (('engine_cmake', cmake), ('omap_musb', musb), ('omap_prm_iva2', iva))},
                      'windows_msvc_x86_backend_condition': 'if(MSVC AND cerfengine_cpu STREQUAL "x86")' in cmake,
                      'no_backend_source': 'src/host_platform_no_backend.cpp' in cmake,
                      'omap_musb_csr_zero_branch': 'low == 0x2u || low == 0x6u' in musb and 'return 0u' in musb,
                      'omap_iva_prcm_stub_header': 'omap3530_prcm_stub_block.h' in iva,
                      'c64x_c6x_iva2_mailbox_path_matches': names,
                      'scope': 'static source inventory only; path matches do not prove implementation absence'}, indent=2))


if __name__ == '__main__':
    main()
