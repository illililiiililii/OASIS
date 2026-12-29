"""Time the PC exception adapter with the synthetic phone, never the desktop."""
import sys

from check92_play import FaultGuest, Pending89, main
from entry92_pc import vector_entry


class EntryGuest(FaultGuest):
    def run_window(self,seconds):
        if type(self.phone_port) is not Pending89:
            raise ValueError('pending synthetic peer required')
        with vector_entry(self.cpu):
            return super().run_window(seconds)


if __name__=='__main__':
    tag, = sys.argv[1:]
    if not __debug__ or not tag.isalnum() or not tag.startswith('mtls89p92videoPendingEntry'):
        raise ValueError('fresh timing trial required')
    main(tag,'retire','pending',guest=EntryGuest)
