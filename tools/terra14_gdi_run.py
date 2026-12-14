"""Run the same virtual-phone workload with software/GDI instead of DirectDraw."""
import sys
import av13_virtual

if len(sys.argv) != 2 or not sys.argv[1].isascii() or not sys.argv[1].isalnum():
    raise SystemExit('Expected a new alphanumeric run name')
name = sys.argv[1]
original = av13_virtual.v.main

def software_main():
    i = sys.argv.index('--acceleration')
    if sys.argv[i+1] != 'directdraw':
        raise ValueError('Unexpected experiment configuration')
    sys.argv[i+1] = 'software'
    return original()

av13_virtual.v.main = software_main
raise SystemExit(av13_virtual.main('h264bsd', name))
