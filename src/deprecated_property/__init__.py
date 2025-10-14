"""
deprecated_property
-------------------

A Lazier version of property+deprecated with a simple & easy interface
inspired after propcache & deprecated-params
"""

from .helpers import (
    deprecated_cached_property,
    deprecated_property,
    deprecated_under_cached_property,
)

__all__ = (
    "deprecated_cached_property",
    "deprecated_property",
    "deprecated_under_cached_property",
)
