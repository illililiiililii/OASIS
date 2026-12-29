/* Optional CPython 3.15 comparison. Register bytes stay in Python.
 * No engine pointer, native state, device writes or retained pin levels.
 * The timer, unknown devices and instrumented sources use their own methods. */
#define PY_SSIZE_T_CLEAN
#include <Python.h>
#include <stdint.h>
#include <string.h>
#if defined(Py_GIL_DISABLED) || !defined(_WIN64)
#error This PC-only experiment requires the Win64 GIL build.
#endif

static uint32_t word(const unsigned char *p)
{
    uint32_t result;
    memcpy(&result,p,sizeof(result));
    return result; /* little-endian PC */
}

/* The names are immutable interned Unicode objects. Look up current values
 * on every traversal, including after a buffer replacement or bank reset. */
static int truth(PyObject *dev,PyObject *attr)
{
    PyObject *value=PyObject_GetAttr(dev,attr);
    if (!value) return -1;
    int set=PyObject_IsTrue(value);
    Py_DECREF(value);
    return set;
}

static uint32_t pins(PyObject *dev,PyObject *attr)
{
    PyObject *value=PyObject_GetAttr(dev,attr);
    if (!value) return 0;
    uint32_t mask=PyLong_AsUnsignedLongMask(value);
    Py_DECREF(value);
    return mask;
}

static int level(long mode,PyObject *dev,PyObject *names)
{
    if (mode==0) {
        PyObject *bit=PyObject_CallNoArgs(dev);
        if (!bit) return -1;
        int on=PyObject_IsTrue(bit);
        Py_DECREF(bit);
        return on;
    }
    PyObject *buf=PyObject_GetAttr(dev,PyTuple_GET_ITEM(names,0));
    if (!buf) return -1;
    if (!PyByteArray_CheckExact(buf) || PyByteArray_GET_SIZE(buf)<0x201) {
        Py_DECREF(buf);
        PyErr_SetString(PyExc_ValueError,"incomplete OMAP bank");
        return -1;
    }
    const unsigned char *p=(const unsigned char *)PyByteArray_AS_STRING(buf);
    int on=0;
    switch (mode) {
    case 1: on=(word(p+0x18)&word(p+0x1c))!=0; break; /* SPI */
    case 2: on=(word(p+12)&word(p+16))!=0; break; /* ISP */
    case 3: on=(word(p+0x130)&word(p+0x134)&word(p+0x138))!=0; break;
    case 4: case 5: case 6: case 7: {
        unsigned pos=(unsigned)(mode-4)*4;
        on=(word(p+8+pos)&word(p+24+pos))!=0;
        break;
    }
    case 8: { /* USB TX, RX, bus enable */
        on=((word(p+2)&word(p+6))|(p[10]&p[11]))!=0;
        break;
    }
    case 9: on=p[0x200]!=0; break; /* USB DMA */
    case 10: { /* I2C */
        unsigned status=p[8],enable=p[4];
        int remaining=truth(dev,PyTuple_GET_ITEM(names,1));
        if (remaining>0) status|=truth(dev,PyTuple_GET_ITEM(names,2))?16U:8U;
        on=(status&enable&31U)!=0;
        break;
    }
    case 11: { /* UART */
        unsigned enable=p[4];
        int rx=truth(dev,PyTuple_GET_ITEM(names,3));
        if (rx>0 && (enable&1)) on=1;
        else if (rx>=0) on=truth(dev,PyTuple_GET_ITEM(names,4))>0 && (enable&2);
        break;
    }
    case 12: { /* GPIO levels and sticky edge status */
        uint32_t en=word(p+0x1c), edge=word(p+0x18), lo=word(p+0x40), hi=word(p+0x44);
        if (en&edge) on=1;
        else {
            uint32_t attached=en&pins(dev,PyTuple_GET_ITEM(names,5));
            if (attached) {
                uint32_t input=pins(dev,PyTuple_GET_ITEM(names,6));
                on=(attached&((~input&lo)|(input&hi)))!=0;
            }
        }
        break;
    }
    default: PyErr_SetString(PyExc_ValueError,"unknown IRQ predicate");
    }
    Py_DECREF(buf);
    return PyErr_Occurred()?-1:on;
}

static PyObject *scan(PyObject *module,PyObject *const *args,Py_ssize_t count)
{
    (void)module;
    if (count!=2 || !PyTuple_CheckExact(args[0]) || PyTuple_GET_SIZE(args[0])!=7) {
        PyErr_SetString(PyExc_TypeError,"IRQ field names and plan required");
        return NULL;
    }
    PyObject *names=args[0], *seq=args[1];
    if (!PyTuple_CheckExact(seq)){
        PyErr_SetString(PyExc_TypeError,"IRQ plan tuple required");
        return NULL;
    }
    PyObject *out=PyList_New(0);
    if (!out) return NULL;
    for (Py_ssize_t i=0;i<PyTuple_GET_SIZE(seq);++i) {
        PyObject *op=PyTuple_GET_ITEM(seq,i);
        if (!PyTuple_CheckExact(op) || PyTuple_GET_SIZE(op)!=4 ||
            !PyLong_CheckExact(PyTuple_GET_ITEM(op,0)) ||
            !PyBool_Check(PyTuple_GET_ITEM(op,1)) || !PyLong_CheckExact(PyTuple_GET_ITEM(op,2))) {
            PyErr_SetString(PyExc_TypeError,"invalid IRQ plan");
            goto fail;
        }
        long mode=PyLong_AsLong(PyTuple_GET_ITEM(op,2));
        if (PyErr_Occurred()) goto fail;
        int on=level(mode,PyTuple_GET_ITEM(op,3),names);
        if (on<0) goto fail;
        if (on && PyTuple_GET_ITEM(op,1)==Py_True &&
            PyList_Append(out,PyTuple_GET_ITEM(op,0))<0) goto fail;
    }
    return out;
fail:
    Py_DECREF(out);
    return NULL;
}

static PyMethodDef methods[]={
    {"scan",(PyCFunction)(void (*)(void))scan,METH_FASTCALL,NULL},
    {NULL,NULL,0,NULL}
};
static struct PyModuleDef definition={
    PyModuleDef_HEAD_INIT,"pins92",NULL,-1,methods,NULL,NULL,NULL,NULL
};
PyMODINIT_FUNC PyInit_pins92(void)
{
    return PyModule_Create(&definition);
}
