# cython: language_level=3, freethreading_compatible=True
from types import GenericAlias

from cpython.dict cimport PyDict_GetItem
from cpython.exc cimport PyErr_WarnEx
from cpython.object cimport PyObject
from cpython.unicode cimport PyUnicode_AsUTF8

# Majority of not all major sections are inspired by propcache

# Still waiting on being able to cimport propcache so
# this library benefits from it's dependency propcache
# SEE: https://github.com/aio-libs/propcache/pull/130


# For now we have to get dirty and must copy all it's cython 
# code off and then inject our warnings inplace starting with 
# cdef extern from "Python.h"
# Luckily I helped contribute my time and energy to the propcache library
# already making it extremely easy for me to mirror.


cdef extern from "Python.h":
    # Call a callable Python object callable with exactly
    # 1 positional argument arg and no keyword arguments.
    # Return the result of the call on success, or raise
    # an exception and return NULL on failure.
    PyObject* PyObject_CallOneArg(
        object callable, object arg
    ) except NULL
    int PyDict_SetItem(
        object dict, object key, PyObject* value
    ) except -1
    void Py_DECREF(PyObject*)



# bitflags are faster than multiple booleans
# as this not only saves memory but also makes
# the private property a bit more
# speedy in checking for deprecation warnings...

DEF FS_NONE = 0
DEF FS_GET = 1 # 1 << 0
DEF FS_SET = 2 # 1 << 1
DEF FS_DEL = 4 # 1 << 2
DEF FS_ALL = FS_GET | FS_SET | FS_DEL


cdef class _wrapped_deprecated_property:
    """Protocol for typehinting and providing functionally for deprecating a property"""
    cdef:
        str message
        object category
        int stacklevel
        int _state
        public object fget
        public object fset
        public object fdel
        public object __deprecated__
        public object __isabstractmethod__
        object doc
        object name

        # cached versions of the deprecated message
        const char* _c_message

    # Duplicate of code form https://docs.python.org/3/howto/descriptor.html#properties
    # but with addtional tools for deprecating properties and modified portions of code
    # there is also a cython version of it for more speed...

    def __init__(
        self,
        message: str,
        object category = DeprecationWarning,
        int stacklevel = 1,
        int state = FS_NONE,
        object fget = None,
        object fset = None,
        object fdel = None,
        object doc=None,
    ) -> None:
        if state <= 0:
            raise ValueError("_wrapped_deprecated_property should have an action to deprecate")
        if state > FS_ALL:
            raise ValueError("Invalid State set for _wrapped_deprecated_property")
        self.message = message
        self._c_message = PyUnicode_AsUTF8(message)
        self.category = category
        self.stacklevel = stacklevel
        self._state = state   
        self.fget = fget
        self.fset = fset
        self.fdel = fdel
        if doc is None and fget is not None:
            doc = fget.__doc__
        self.doc = doc
        self.__deprecated__ = message
        self.__isabstractmethod__ = False
        # remain at None until offically set... 
        self.name = None

    # bypassing some different problmes with __slots__ to improve speed...
    @property
    def __doc__(self):
        return self.doc

    @property
    def __name__(self):
        return self.name

    def __set_name__(self, object owner, str name):
        self.name = name

    def __get__(self, object obj, object owner):
        cdef PyObject* ret
        if obj is None:
            return self
        if self.fget is None:
            raise AttributeError
        if self._state & FS_GET:
            PyErr_WarnEx(self.category, self._c_message, self.stacklevel)
        
        ret = PyObject_CallOneArg(self.fget, obj)
        if ret == NULL:
            raise
        Py_DECREF(ret)
        return <object>ret


    def __set__(self, object obj, object value):
        if self.fset is None:
            raise AttributeError
        if self._state & FS_SET:
            PyErr_WarnEx(self.category, self._c_message, self.stacklevel)
        self.fset(obj, value)

    def __delete__(self, object obj):
        if self.fdel is None:
            raise AttributeError
        if self._state & FS_DEL:
            PyErr_WarnEx(self.category, self._c_message, self.stacklevel)
        self.fdel(obj)
    

    # These have just a few more attributes to them than the original code were borrowing from.
    def getter(self, object fget):
        return self.__class__(
            self.message,
            self.category,
            self.stacklevel,
            self._state,
            fget,
            self.fset,
            self.fdel,
            self.doc,
        )

    def setter(self, object fset):        
        return self.__class__(
            self.message,
            self.category,
            self.stacklevel,
            self._state,
            self.fget,
            fset,
            self.fdel,
            self.doc,
        )


    def deleter(self, object fdel):
        return self.__class__(
            self.message,
            self.category,
            self.stacklevel,
            self._state,
            self.fget,
            self.fset,
            fdel,
            self.doc,
        )

    __class_getitem__ = classmethod(GenericAlias)



cdef class _wrapped_deprecated_under_cached_property:
    """Carries with it a deprecated version of `under_cached_property`
    which is a property who's class must carry a `_cache` dictionary
    type variable"""

    cdef: 
        readonly object wrapped
        object name
        object message
        object category
        int stacklevel
        const char* _c_message

    def __init__(
        self, 
        object message,
        object category,
        int stacklevel,
        object wrapped
    ):
        self.message = message
        self.category = category
        self.stacklevel = stacklevel
        self._c_message = PyUnicode_AsUTF8(message)

        self.wrapped = wrapped
        self.name = wrapped.__name__

    @property
    def __doc__(self):
        return self.wrapped.__doc__

    def __get__(self, object inst, object owner):
        if inst is None:
            return self

        PyErr_WarnEx(self.category, self._c_message, self.stacklevel)
        
        cdef dict cache = inst._cache
        cdef PyObject* val = PyDict_GetItem(cache, self.name)
        if val == NULL:
            val = PyObject_CallOneArg(self.wrapped, inst)
            PyDict_SetItem(cache, self.name, val)
            Py_DECREF(val)
        return <object>val

    def __set__(self, inst, value):
        raise AttributeError("cached property is read-only")

    __class_getitem__ = classmethod(GenericAlias)


cdef class _wrapped_deprecated_cached_property:
    """Carries with it a deprecated version of `propcache.cached_property`
    used for warning developers that this `cached_property` is deprecated
    """

    cdef:
        readonly object func
        object name
        object message
        object category
        int stacklevel
        const char* _c_message

    def __init__(self,
        object message,
        object category,
        int stacklevel, 
        object func):
        self.func = func
        self.name = None
        self.message = message
        self.category = category
        self.stacklevel = stacklevel
        self._c_message = PyUnicode_AsUTF8(message)

    @property
    def __doc__(self):
        return self.func.__doc__

    def __set_name__(self, owner, object name):
        if self.name is None:
            self.name = name
        elif name != self.name:
            raise TypeError(
                "Cannot assign the same cached_property to two different names "
                f"({self.name!r} and {name!r})."
            )

    def __get__(self, inst, owner):
        if inst is None:
            return self
        if self.name is None:
            raise TypeError(
                "Cannot use cached_property instance"
                " without calling __set_name__ on it.")

        # Warn that this property is deprecated
        PyErr_WarnEx(self.category, self._c_message, self.stacklevel)
        cdef dict cache = inst.__dict__
        cdef PyObject* val = PyDict_GetItem(cache, self.name)
        if val is NULL:
            val = PyObject_CallOneArg(self.func, inst)
            PyDict_SetItem(cache, self.name, val)
            Py_DECREF(val)
        return <object>val

    __class_getitem__ = classmethod(GenericAlias)


cdef class deprecated_property:
    """Labels that a property is deprecated
    this is more quick and dirty than wrapping a
    property and deprecated wrapper together and it
    helps deliver faster performance as well...

    It is wrapped as a factory to enable multiple properties to inherit the same 
    issue but also to ensure that properties being deprecated are wrapped in
    """
    cdef:
        public object message
        public object category
        public int stacklevel
        # private
        int _state



    def __init__(
        self,
        message: str,
        /,
        *,
        object category = DeprecationWarning,
        int stacklevel = 1,
        # Other important options of deprecation such as removal
        # of just fget, fset or fdel
        bint fget = True,
        bint fset = True,
        bint fdel = True,
    ) -> None:
        if not isinstance(message, str):
            raise TypeError(
                "Expected an object of type str for 'message', not "
                f"{type(message).__name__!r}"
            )
        self.message = message
        self.category = category
        self.stacklevel = stacklevel
        self._state = FS_NONE

        if not any((fget, fset, fdel)):
            # allowing this to pass defeats the purpose
            raise ValueError("at lease one of fget, fset, fdel must be true")
        
        # Allow Picking and choosing which functions should be deprecated
        # defaults to being all of them...
        # This includes making a property immutable in a future update for instance...
        if fget:
            self._state |= FS_GET
        if fset:
            self._state |= FS_SET
        if fdel:
            self._state |= FS_DEL


    def __call__(
        self,
        object fget,
        object fset = None,
        object fdel = None,
        object doc = None,
    ):
        """Wraps a property member descriptor labled as being deprecated and that other developers & users 
        should act accordingly"""
        return _wrapped_deprecated_property(
            self.message, self.category, self.stacklevel + 1, self._state, fget, fset, fdel, doc
        )

cdef class deprecated_cached_property:
    """A Wrapped factory for deprecating a given propcache.cached_property

    It is wrapped as a factory to enable multiple properties to inherit the same 
    issue but also to ensure that properties being deprecated are wrapped in
    """
    cdef:
        public object message
        public object category
        public int stacklevel

    def __init__(
        self,
        object message,
        /,
        *,
        object category = DeprecationWarning,
        int stacklevel = 1,
    ) -> None:
        if not isinstance(message, str):
            raise TypeError(
                "Expected an object of type str for 'message', not "
                f"{type(message).__name__!r}"
            )
        self.message = message 
        self.category = category
        self.stacklevel = stacklevel
    
    def __call__(self, func):
        return _wrapped_deprecated_cached_property(
            self.message,
            self.category,
            self.stacklevel + 1,
            func
        )


cdef class deprecated_under_cached_property:
    """A Wrapped factory for deprecating a given propcache.under_cached_property

    It is wrapped as a factory to enable multiple properties to inherit the same 
    issue but also to ensure that properties being deprecated are wrapped in
    """

    cdef:
        public object message
        public object category
        public int stacklevel

    def __init__(
        self,
        object message,
        /,
        *,
        object category = DeprecationWarning,
        int stacklevel = 1,
    ) -> None:
        if not isinstance(message, str):
            raise TypeError(
                "Expected an object of type str for 'message', not "
                f"{type(message).__name__!r}"
            )
        self.message = message 
        self.category = category
        self.stacklevel = stacklevel
    
    def __call__(self, object func):
        return _wrapped_deprecated_under_cached_property(
            self.message,
            self.category,
            self.stacklevel + 1,
            func
        )