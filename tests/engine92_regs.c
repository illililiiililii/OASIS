/* Private Win64 lab: synchronous scalar reads from the current Unicorn ARM engine.
 * No emulation, CP15, memory or device access in this adapter. */
#define PY_SSIZE_T_CLEAN
#include <Python.h>
#include <unicorn/unicorn.h>

#if UC_API_MAJOR != 2 || UC_API_MINOR != 1 || UC_API_PATCH != 4 || defined(Py_GIL_DISABLED)
#error Use the reviewed release and interpreter.
#endif

static PyObject *one_read(PyObject *module, PyObject *const *args, Py_ssize_t count)
{
    (void)module;
    if (count != 2 || !PyLong_CheckExact(args[1])) {
        PyErr_SetString(PyExc_TypeError, "ARM engine and register required");
        return NULL;
    }
    long id = PyLong_AsLong(args[1]);
    if (id == -1 && PyErr_Occurred()) return NULL;
    if (!(id >= UC_ARM_REG_R0 && id <= UC_ARM_REG_R12) &&
        id != UC_ARM_REG_LR && id != UC_ARM_REG_SP && id != UC_ARM_REG_PC &&
        id != UC_ARM_REG_CPSR && id != UC_ARM_REG_SPSR) {
        PyErr_SetString(PyExc_ValueError, "not a 32-bit scalar");
        return NULL;
    }

    /* args[0] holds a live engine throughout the call. Never retain an
     * engine pointer or the last value across two reads. */
    PyObject *handle = PyObject_GetAttrString(args[0], "_uch");
    if (!handle) return NULL;
    PyObject *value = PyObject_GetAttrString(handle, "value");
    Py_DECREF(handle);
    if (!value) return NULL;
    if (!PyLong_CheckExact(value)) {
        Py_DECREF(value);
        PyErr_SetString(PyExc_ValueError, "closed ARM engine");
        return NULL;
    }
    uc_engine *engine = PyLong_AsVoidPtr(value);
    Py_DECREF(value);
    if (!engine) {
        if (!PyErr_Occurred()) PyErr_SetString(PyExc_ValueError, "no ARM engine");
        return NULL;
    }
    uint64_t result = 0;
    uc_err status = uc_reg_read(engine, (int)id, &result);
    if (status != UC_ERR_OK) return PyLong_FromLong(-(long)status);
    return PyLong_FromUnsignedLongLong(result);
}

static PyMethodDef methods[] = {
    {"read", (PyCFunction)(void (*)(void))one_read, METH_FASTCALL, NULL},
    {NULL, NULL, 0, NULL}
};
static struct PyModuleDef definition = {
    PyModuleDef_HEAD_INIT, "scalar92", NULL, -1, methods, NULL, NULL, NULL, NULL
};
PyMODINIT_FUNC PyInit_scalar92(void)
{
    return PyModule_Create(&definition);
}
