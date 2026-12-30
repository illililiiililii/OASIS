import ctypes as c
import unittest
from unittest.mock import patch

from oasis92_sink import _owned_string,endpoint_id


class TestOwnership(unittest.TestCase):
    def query(self,value,status=0,error=False):
        self.memory=c.create_unicode_buffer(value) if value is not None else None
        address=c.addressof(self.memory) if self.memory is not None else None
        self.released=[]
        def get(out):
            c.cast(out,c.POINTER(c.c_void_p))[0]=address
            if error:
                raise RuntimeError('device removed')
            return status
        def free(pointer):
            self.released.append(c.cast(pointer,c.c_void_p).value)
            if self.memory is not None:
                self.memory.value=''
        with patch('oasis92_sink._free_task_memory',return_value=free):
            try:
                return _owned_string(get)
            finally:
                self.assertEqual(self.released,[address])

    def test_copy_before_release(self):
        self.assertEqual(self.query('장치 A2DP'), '장치 A2DP')
        self.assertEqual(self.memory.value,'')

    def test_empty_and_null(self):
        self.assertEqual(self.query(''),'')
        self.assertIsNone(self.query(None))

    def test_hresult(self):
        with self.assertRaises(OSError):
            self.query('old',status=-1)

    def test_exception(self):
        with self.assertRaisesRegex(RuntimeError,'device removed'):
            self.query('old',error=True)

    def test_no_implicit_conversion(self):
        with self.assertRaises(AttributeError):
            endpoint_id(object())
