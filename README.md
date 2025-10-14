# deprecated-property
Deprecation python wrapper for properties inspired by deprecated-params and propcache.
It is a fork of propcache for providing the following properties the ability to show deprecated
warnings. It also comes with cython speedups for those questioning if it can perform as well
as combining property with warnings.deprecated. The goal was to beat it in speed and be as 
lazy as possible as well as being small and disposable later simillar to it's brother
deprecated-params.

- property (python standard library)
- propcache.cached_property
- propcache.under_cached_property

# Usage
To reap the rewards of needing less lines of code over needing 2 wrappers The goal was 
being single-lined as well as only needing to emit a single message about it.

## Normal Use Cases

```python
from deprecated_property import deprecated_property

# in this example we simulate renaming nameservers to servers 
# to warn developers to move to using the servers property instead.

class DNSResolver:

    def servers(self) -> list[str]:
        return self.servers

    @deprecated_property("nameservers was renamed to servers and will be removed soon")
    def nameservers(self) -> list[str]:
        return self.servers

```


## Making just editing propterties deprecated
There may be special edge-case scenarios where an object that was mutable may turn immutable
in future updates. deprecated-property plans to be there for those exact scenarios.

```python
from deprecated_property import deprecated_property


class DNSResolver:
    @deprecated_property("server editing will be removed in a future update", fset=True, fget=False)
    def servers(self) -> list[str]:
        return self.servers


    # Only this portion of code is deprecated because we specified that fset is true and fget is False
    # We can do the same for fdel if we really cared about it as well...
    @servers.setter
    def servers(self, value:list[str]):
        self.servers = value

```

