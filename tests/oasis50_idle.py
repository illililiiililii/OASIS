"""Ensure explicit PC stop is observed without an LCD frame or a phone."""
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
from types import SimpleNamespace
from unittest.mock import patch
from oasis47_phone import Trial,v


if __name__=='__main__':
    with TemporaryDirectory() as root, patch.object(v.NativeMenuVideoRun,'service_idle_touch') as old:
        m=object.__new__(Trial)
        m.trial_operator=SimpleNamespace(path=Path(root))
        m.closing=Event()
        m.clock_ticks=lambda:123
        command=Path(root)/'input'
        for content in (None,'arm','tap 10 10','end'):
            if content:
                command.write_text(content+'\n')
            Trial.service_idle_touch(m,0.1)
            assert m.closing.is_set()==(content=='end')
            assert command.exists()==(content in ('arm','tap 10 10'))
        assert old.call_count==4
        print('idle end and untouched pending input OK')
