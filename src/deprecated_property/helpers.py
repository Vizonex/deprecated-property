import os
import sys
from typing import TYPE_CHECKING

# More or less just a mirror of propcache with additional code/data
# to work with...


# Not using enviornment variables yet since were not ready
# for all that advanced shit yet...
USE_EXTENSIONS = sys.implementation.name == "cpython"

# isort: off
if TYPE_CHECKING:
    from ._helpers_py import deprecated_cached_property as deprecated_cached_property_py
    from ._helpers_py import (
        deprecated_under_cached_property as deprecated_under_cached_property_py,
    )
    from ._helpers_py import deprecated_property as deprecated_property_py

    deprecated_cached_property = deprecated_cached_property_py
    deprecated_under_cached_property = deprecated_under_cached_property_py
    deprecated_property = deprecated_property_py

elif USE_EXTENSIONS:  # pragma: no branch
    try:
        from ._helpers_c import (
            deprecated_cached_property as deprecated_cached_property_c,
        )
        from ._helpers_c import (
            deprecated_under_cached_property as deprecated_under_cached_property_c,
        )
        from ._helpers_c import deprecated_property as deprecated_property_c

        deprecated_cached_property = deprecated_cached_property_c
        deprecated_under_cached_property = deprecated_under_cached_property_c
        deprecated_property = deprecated_property_c

        from ._helpers_py import (
            deprecated_cached_property as deprecated_cached_property_py,
        )
        from ._helpers_py import (
            deprecated_under_cached_property as deprecated_under_cached_property_py,
        )
        from ._helpers_py import deprecated_property as deprecated_property_py

    except ImportError:  # pragma: no cover
        from ._helpers_py import (
            deprecated_cached_property as deprecated_cached_property_py,
        )
        from ._helpers_py import (
            deprecated_under_cached_property as deprecated_under_cached_property_py,
        )
        from ._helpers_py import deprecated_property as deprecated_property_py

        deprecated_cached_property = deprecated_cached_property_py
        deprecated_under_cached_property = deprecated_under_cached_property_py
        deprecated_property = deprecated_property_py

else:
    from ._helpers_py import deprecated_cached_property as deprecated_cached_property_py
    from ._helpers_py import (
        deprecated_under_cached_property as deprecated_under_cached_property_py,
    )
    from ._helpers_py import deprecated_property as deprecated_property_py

    deprecated_cached_property = deprecated_cached_property_py
    deprecated_under_cached_property = deprecated_under_cached_property_py
    deprecated_property = deprecated_property_py
