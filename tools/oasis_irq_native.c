/* Optional PC IRQ selection: preserve source order and all source calls. */
#define PY_SSIZE_T_CLEAN
#include <Python.h>

static PyObject *first_pending(PyObject *self, PyObject *controller)
{
    PyObject *checks = NULL, *first = NULL;
    Py_ssize_t i = 0;
    (void)self;
    checks = PyObject_GetAttrString(controller, "_irq_checks");
    if (!checks) return NULL;
    if (checks == Py_None) {
        PyObject *pending = PyObject_CallMethod(controller, "pending", NULL);
        Py_DECREF(checks);
        if (!pending) return NULL;
        Py_ssize_t size = PySequence_Size(pending);
        if (size < 0) { Py_DECREF(pending); return NULL; }
        first = size ? PySequence_GetItem(pending, 0) : Py_NewRef(Py_None);
        Py_DECREF(pending);
        return first;
    }
    if (!PyList_Check(checks)) {
        Py_DECREF(checks);
        PyErr_SetString(PyExc_TypeError, "IRQ checks must be a list");
        return NULL;
    }
    while (i < PyList_Size(checks)) {
        PyObject *item = PySequence_GetItem(checks, i++);
        PyObject *irq = NULL, *sample = NULL, *routed = NULL, *result = NULL;
        int active, route;
        if (!item) goto error;
        if (!PyTuple_Check(item) || PyTuple_Size(item) != 3) {
            Py_DECREF(item);
            PyErr_SetString(PyExc_ValueError, "invalid IRQ check");
            goto error;
        }
        /* The owned tuple keeps unpacked values alive if sample mutates the list. */
        irq = PyTuple_GetItem(item, 0);
        sample = PyTuple_GetItem(item, 1);
        routed = PyTuple_GetItem(item, 2);
        result = PyObject_CallNoArgs(sample);
        if (!result) { Py_DECREF(item); goto error; }
        active = PyObject_IsTrue(result);
        Py_DECREF(result);
        if (active < 0) { Py_DECREF(item); goto error; }
        route = !active || routed == Py_False ? 0 : routed == Py_True ? 1 : PyObject_IsTrue(routed);
        if (route < 0) { Py_DECREF(item); goto error; }
        if (route && !first) first = Py_NewRef(irq);
        Py_DECREF(item);
    }
    Py_DECREF(checks);
    return first ? first : Py_NewRef(Py_None);
error:
    Py_XDECREF(first);
    Py_DECREF(checks);
    return NULL;
}

static PyMethodDef methods[] = {
    {"first_pending", (PyCFunction)first_pending, METH_O, "Return first routed IRQ after polling every source."},
    {NULL, NULL, 0, NULL}
};
static struct PyModuleDef module = {PyModuleDef_HEAD_INIT, "oasis_irq_native", NULL, -1, methods};
PyMODINIT_FUNC PyInit_oasis_irq_native(void) { return PyModule_Create(&module); }
