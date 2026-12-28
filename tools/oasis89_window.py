"""Opt-in PC storage transport. Keep the reference and all guest behavior."""
from gd13my_usb_storage import ReadOnlyUsbStorage


class Window89(ReadOnlyUsbStorage):
    """O(1) host suffix views for READ payloads, never change packet types."""

    def write(self,endpoint,data):
        super().write(endpoint,data)
        # One immutable IN payload followed by one CSW. A new CBW cannot
        # be accepted while any previous response remains on this endpoint.
        if len(self.incoming)==2:
            payload=self.incoming[0]
            if type(payload) is bytes and len(payload)>self.packet_size:
                self.incoming[0]=memoryview(payload)

    def read(self,endpoint,size):
        data=super().read(endpoint,size)
        return data.tobytes() if isinstance(data,memoryview) else data
