"""Best-effort identification of known Python WinCE launchers for PC probes.

This is not a system-wide lock: inaccessible processes, renamed launchers and
non-Python engines may not be detectable. Check the process list separately.
"""

GUEST_LAUNCHERS = (
    'oasis_perf_boot.py', 'oasis_stream_guest.py', 'oasis_live_phone.py',
    'view_gd13my.py', 'emulate_gd13my.py', 'observe-phases-',
)


def known_guest_candidate(name, command_line):
    if not (name or '').lower().startswith('python'):
        return False
    command = ' '.join(command_line or ()).lower()
    return any(launcher in command for launcher in GUEST_LAUNCHERS)
