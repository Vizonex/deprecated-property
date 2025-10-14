from __future__ import annotations

import pytest
from deprecated_property.helpers import USE_EXTENSIONS
from deprecated_property.helpers import (
    deprecated_property_py,
    deprecated_under_cached_property_py,
    deprecated_cached_property_py,
    deprecated_property,
    deprecated_cached_property,
    deprecated_under_cached_property,
)

import warnings


class TornadoWarning(Warning):
    """As seen on tv and from your smartphones"""


IDS = ("py", "c") if USE_EXTENSIONS else "py"


@pytest.fixture(
    params=(deprecated_under_cached_property_py, deprecated_under_cached_property)
    if USE_EXTENSIONS
    else (deprecated_under_cached_property_py,),
    ids=IDS,
)
def under_cached_property(
    request: pytest.FixtureRequest,
) -> type[deprecated_under_cached_property]:
    return request.param


@pytest.fixture(
    params=(deprecated_cached_property_py, deprecated_cached_property)
    if USE_EXTENSIONS
    else (deprecated_cached_property_py,),
    ids=IDS,
)
def cached_property(request: pytest.FixtureRequest) -> type[deprecated_cached_property]:
    return request.param


@pytest.fixture(
    params=(deprecated_property_py, deprecated_property)
    if USE_EXTENSIONS
    else (deprecated_property_py),
    ids=IDS,
)
def normal_deprecated_property(
    request: pytest.FixtureRequest,
) -> type[deprecated_property]:
    return request.param


def test_deprecated_proptery_get(normal_deprecated_property: type[deprecated_property]):
    class A:
        def __init__(self, foo: str | None = None):
            self.foo = foo

        @normal_deprecated_property("my_property is deprecated")
        def my_property(self):
            return self.foo

    foo = A("foo")
    with pytest.warns(DeprecationWarning):
        _ = foo.my_property


def test_deprecated_proptery_set(normal_deprecated_property: type[deprecated_property]):
    class A:
        def __init__(self, foo: str | None = None):
            self.foo = foo

        @normal_deprecated_property(
            "editing my_property is deprecated and discouraged",
            category=TornadoWarning,
            fget=False,
            fset=True,
        )
        def my_property(self):
            return self.foo

        @my_property.setter
        def my_property(self, value: str):
            self.foo = value

    foo = A("foo")
    # Doesn't raise...
    with warnings.catch_warnings():
        assert foo.my_property == "foo"

    with pytest.warns(TornadoWarning):
        foo.my_property = "*pokes with stick*"


def test_deprecated_cached_property(
    cached_property: type[deprecated_cached_property],
) -> None:
    class A:
        def __init__(self, foo: int) -> None:
            self.foo = foo

        @cached_property("hippity hoppity this is my property")
        def my_property(self) -> int:
            return self.foo + 1

    x = A(1)
    with pytest.warns(DeprecationWarning):
        assert x.my_property == 2


def test_deprecated_cached_property_custom_warning(
    cached_property: type[deprecated_cached_property],
) -> None:
    class A:
        def __init__(self, foo: int) -> None:
            self.foo = foo

        @cached_property("hippity hoppity this is my property", category=TornadoWarning)
        def my_property(self) -> int:
            return self.foo + 1

    x = A(1)
    with pytest.warns(TornadoWarning):
        assert x.my_property == 2


def test_deprecated_under_cached_property(
    under_cached_property: type[deprecated_under_cached_property],
) -> None:
    class A:
        def __init__(self, foo: int) -> None:
            self._cache = {}
            self.foo = foo

        @under_cached_property("hippity hoppity this is my property")
        def my_property(self) -> int:
            return self.foo + 1

    x = A(1)
    with pytest.warns(DeprecationWarning):
        assert x.my_property == 2
        assert x._cache["my_property"] == 2


def test_deprecated_cached_property_custom_warning(
    under_cached_property: type[deprecated_under_cached_property],
) -> None:
    class A:
        def __init__(self, foo: int) -> None:
            self._cache = {}
            self.foo = foo

        @under_cached_property(
            "hippity hoppity this is my property", category=TornadoWarning
        )
        def my_property(self) -> int:
            return self.foo + 1

    x = A(1)
    with pytest.warns(TornadoWarning):
        assert x.my_property == 2
        assert x._cache["my_property"] == 2
