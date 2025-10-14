from __future__ import annotations

import sys
import warnings
from types import GenericAlias
from typing import (
    Any,
    Callable,
    Generic,
    Mapping,
    Optional,
    Protocol,
    Type,
    TypeVar,
    overload,
)

if sys.version_info < (3, 11):
    from typing_extensions import Self
else:
    from typing import Self

if sys.version_info < (3, 10):
    from typing_extensions import ParamSpec
else:
    from typing import ParamSpec

from propcache import under_cached_property

_T = TypeVar("_T")
_R = TypeVar("_R")
P = ParamSpec("P")


# bitflags are faster than multiple booleans
# as this not only saves memory but also makes
# the private property a bit more
# speedy in checking for deprecation warnings...

FS_NONE = 0
FS_GET = 1  # 1 << 0
FS_SET = 2  # 1 << 1
FS_DEL = 4  # 1 << 2
FS_ALL = FS_GET | FS_SET | FS_DEL


class _wrapped_deprecated_property(Generic[_T, _R]):
    """Protocol for typehinting and providing functionally for deprecating a property"""

    __deprecated__: str
    fget: Optional[Callable[[_T], _R]]
    fset: Optional[Callable[[_T, _R], None]]
    fdel: Optional[Callable[[_T], None]]
    __isabstractmethod__: bool

    __slots__ = (
        "message",
        "category",
        "stacklevel",
        "_state",
        "fget",
        "fset",
        "fdel",
        "__deprecated__",
        "__isabstractmethod__",
        "doc",
        "name",
    )

    # Duplicate of code form https://docs.python.org/3/howto/descriptor.html#properties
    # but with addtional tools for deprecating properties and modified portions of code
    # there is also a cython version of it for more speed...

    def __init__(
        self,
        message: str,
        category: Optional[Type[Warning]] = DeprecationWarning,
        stacklevel: int = 1,
        state: int = FS_NONE,
        fget: Optional[Callable[[_T], _R]] = None,
        fset: Optional[Callable[[_T, _R], None]] = None,
        fdel: Optional[Callable[[_T], None]] = None,
        doc=None,
    ) -> None:
        if state <= 0:
            raise ValueError(
                "_wrapped_deprecated_property should have an action to deprecate"
            )
        if state > FS_ALL:
            raise ValueError("Invalid State set for _wrapped_deprecated_property")
        self.message = message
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

    def __set_name__(self, owner: Type[Any], name: str):
        self.name = name

    @overload
    def __get__(self, obj: None, owner: Type[Any], /) -> Self: ...
    @overload
    def __get__(self, obj: _T, owner: Type[Any] | None = None, /) -> _R: ...

    def __get__(self, obj: _T | None, owner: Type[Any] | None = None) -> Self | _R:
        if obj is None:
            return self
        if self.fget is None:
            raise AttributeError
        if self._state & FS_GET:
            warnings.warn(self.message, self.category, self.stacklevel)
        return self.fget(obj)

    def __set__(self, obj: _T, value):
        if self.fset is None:
            raise AttributeError
        if self._state & FS_SET:
            warnings.warn(self.message, self.category, self.stacklevel)
        self.fset(obj, value)

    def __delete__(self, obj: _T):
        if self.fdel is None:
            raise AttributeError
        if self._state & FS_DEL:
            warnings.warn(self.message, self.category, self.stacklevel)
        self.fdel(obj)

    # These have just a few more attributes to them than the original code were borrowing from.
    def getter(self, fget: Optional[Callable[[Any], Any]]) -> Self:
        return self.__class__(
            self.message,
            self.category,
            self.stacklevel,
            self._state,
            fget,
            self.fset,
            self.fdel,
            self.__doc__,
        )

    def setter(self, fset: Optional[Callable[[Any, Any]]]) -> Self:
        return self.__class__(
            self.message,
            self.category,
            self.stacklevel,
            self._state,
            self.fget,
            fset,
            self.fdel,
            self.__doc__,
        )

    def deleter(self, fdel: Optional[Callable[[Any], None]]) -> Self:
        return self.__class__(
            self.message,
            self.category,
            self.stacklevel,
            self._state,
            self.fget,
            self.fset,
            fdel,
            self.__doc__,
        )

    __class_getitem__ = classmethod(GenericAlias)


# aiolibs maintainers I need this exact same shit too :(
# the reason for subclassing the whole property is to be faster
# than calling (under_cached_property + deprecated)
# wrapping this as a function doesn't sound confortable me at all
# since speed should should be more of a concern than anything else.

_Cache = TypeVar("_Cache", bound=Mapping[str, Any])


class _CacheImpl(Protocol[_Cache]):
    _cache: _Cache


class _wrapped_deprecated_under_cached_property(under_cached_property[_T]):
    """Carries with it a deprecated version of `under_cached_property`
    which is a property who's class must carry a `_cache` dictionary
    type variable"""

    def __init__(
        self,
        message: str,
        category: Optional[Type[Warning]],
        stacklevel: int,
        wrapped: Callable[[Any], _T],
    ):
        self.message = message
        self.category = category
        self.stacklevel = stacklevel
        # XXX: Reimplemented due to being private in cython
        self._name = wrapped.__name__
        super().__init__(wrapped)

    @property
    def __deprecated__(self) -> str:
        """used as another way to determine if an under_cached_property is deprecated"""
        return self.message

    # subclass has everything else implemented...
    # we just need to alter a few things with __get__

    def __get__(
        self, inst: Optional[_CacheImpl[Any]], owner: Optional[type[object]] = None
    ) -> _T | Self:
        if inst is None:
            return self
        # inject warning
        warnings.warn(self.message, self.category, self.stacklevel)
        try:
            return inst._cache[self._name]  # type: ignore[no-any-return]
        except KeyError:
            val = self.wrapped(inst)
            inst._cache[self._name] = val
            return val


_sentinal = object()


class _wrapped_deprecated_cached_property(Generic[_T]):
    """Carries with it a deprecated version of `propcache.cached_property`
    used for warning developers that this `cached_property` is deprecated"""

    __slots__ = ("message", "category", "stacklevel", "func", "name")

    def __init__(
        self,
        message: str,
        category: Optional[Type[Warning]],
        stacklevel: int,
        func: Callable[[Any], _T],
    ):
        self.message = message
        self.category = category
        self.stacklevel = stacklevel
        self.func = func
        self.name = None

    @property
    def __deprecated__(self):
        return self.message

    @property
    def __doc__(self):
        return self.func.__doc__

    def __set_name__(self, owner: Type[Any], name: str):
        if self.name is None:
            self.name = name
        elif name != self.name:
            raise TypeError(
                "Cannot assign the same cached_property to two different names "
                f"({self.name!r} and {name!r})."
            )

    @overload
    def __get__(self, inst: None, owner: Type[Any], /) -> Self: ...
    @overload
    def __get__(self, inst: _T, owner: Type[Any] | None = None, /) -> _T: ...

    def __get__(self, inst: Any, owner: Any):
        if inst is None:
            return self
        if self.name is None:
            raise TypeError(
                "Cannot use cached_property instance"
                " without calling __set_name__ on it."
            )

        # inject warning or deprecation.
        warnings.warn(self.message, self.category, self.stacklevel)

        cache = inst.__dict__
        val = cache.get(self.name, _sentinal)
        if val is _sentinal:
            val = self.func(inst)
            cache[self.name] = val
        return val

    __class_getitem__ = classmethod(GenericAlias)


class deprecated_property:
    """Labels that a property is deprecated
    this is more quick and dirty than wrapping a
    property and deprecated wrapper together and it
    helps deliver faster performance as well...

    It is wrapped as a factory to enable multiple properties to inherit the same
    issue but also to ensure that properties being deprecated are wrapped in
    """

    __slots__ = ("message", "category", "stacklevel", "_state")

    def __init__(
        self,
        message: str,
        /,
        *,
        category: Optional[Type[Warning]] = DeprecationWarning,
        stacklevel: int = 1,
        # Other important options of deprecation such as removal
        # of just fget, fset or fdel
        fget: bool = True,
        fset: bool = True,
        fdel: bool = True,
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
        fget: Callable[[_T], _R],
        fset: Optional[Callable[[_T, _R], None]] = None,
        fdel: Optional[Callable[[_T], None]] = None,
        doc: Optional[str] = None,
    ) -> _wrapped_deprecated_property[_T, _R]:
        """Wraps a property member descriptor labled as being deprecated and that other developers & users
        should act accordingly"""
        return _wrapped_deprecated_property(
            self.message,
            self.category,
            self.stacklevel + 1,
            self._state,
            fget,
            fset,
            fdel,
            doc,
        )


class deprecated_cached_property:
    """A Wrapped factory for deprecating a given propcache.cached_property

    It is wrapped as a factory to enable multiple properties to inherit the same
    issue but also to ensure that properties being deprecated are wrapped in
    """

    __slots__ = ("message", "category", "stacklevel")

    def __init__(
        self,
        message: str,
        /,
        *,
        category: Optional[Type[Warning]] = DeprecationWarning,
        stacklevel: int = 1,
    ) -> None:
        self.message = message
        self.category = category
        self.stacklevel = stacklevel

    def __call__(
        self, func: Callable[[Any], _T]
    ) -> _wrapped_deprecated_cached_property[_T]:
        return _wrapped_deprecated_cached_property(
            self.message, self.category, self.stacklevel + 1, func
        )


class deprecated_under_cached_property:
    """A Wrapped factory for deprecating a given propcache.under_cached_property

    It is wrapped as a factory to enable multiple properties to inherit the same
    issue but also to ensure that properties being deprecated are wrapped in
    """

    __slots__ = ("message", "category", "stacklevel")

    def __init__(
        self,
        message: str,
        /,
        *,
        category: Optional[Type[Warning]] = DeprecationWarning,
        stacklevel: int = 1,
    ) -> None:
        self.message = message
        self.category = category
        self.stacklevel = stacklevel

    def __call__(
        self, wrapped: Callable[[Any], _T]
    ) -> _wrapped_deprecated_under_cached_property[_T]:
        return _wrapped_deprecated_under_cached_property(
            self.message, self.category, self.stacklevel + 1, wrapped
        )
