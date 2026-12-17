"""Explicit PC-only RGB565 color-key experiment; not installed in a viewer."""
import ctypes as c


class KeyBlender:
    def __init__(self, library):
        self.lib = c.CDLL(str(library))
        self.fn = self.lib.oasis_rgb565_key
        self.fn.argtypes = (c.c_void_p, c.c_size_t, c.c_size_t, c.c_void_p, c.c_size_t,
                            c.c_size_t, c.c_size_t, c.c_size_t, c.c_uint16,
                            c.c_void_p, c.c_size_t)
        self.fn.restype = c.c_int
        self.calls = 0

    @staticmethod
    def _pointer(data):
        if isinstance(data, bytes):
            return c.c_char_p(data)
        if isinstance(data, bytearray):
            return (c.c_ubyte * len(data)).from_buffer(data)
        raise TypeError('expected bytes or bytearray')

    def blend(self, front, front_stride, back, back_stride, width, height, key):
        if (not isinstance(width, int) or not isinstance(height, int) or
                not 1 <= width <= 2048 or not 1 <= height <= 2048 or
                not isinstance(key, int) or not 0 <= key <= 65535 or
                not isinstance(front_stride, int) or not isinstance(back_stride, int) or
                not width * 2 <= front_stride <= 20479 or not width * 2 <= back_stride <= 20479):
            raise ValueError('invalid layout')
        front_ptr, back_ptr = self._pointer(front), self._pointer(back)
        output = bytearray(width * height * 2)
        out_ptr = (c.c_ubyte * len(output)).from_buffer(output)
        if not self.fn(front_ptr, len(front), front_stride, back_ptr, len(back), back_stride,
                       width, height, key, out_ptr, len(output)):
            raise ValueError('truncated scanout')
        self.calls += 1
        return bytes(output)
