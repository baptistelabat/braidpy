# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Old names kept working after a rename, each saying its new name.

braidpy spells its names in American English, as Python and its libraries
do (``color``, ``center``, ``neighbor``); a name once spelled otherwise goes
on answering, with a :class:`DeprecationWarning`, so code written against
it does not break.
"""

from __future__ import annotations

import functools
import sys
import warnings
from collections.abc import Callable, Mapping, Sequence
from typing import Any, Optional, TypeVar

F = TypeVar("F", bound=Callable[..., Any])


# The caller of the old name: the first frame past braidpy._renamed, so a
# warning points at the code that used it, however deeply the old name was
# answered from here.
def _caller(frame: Any) -> int:
    level = 1
    while frame and frame.f_globals.get("__name__", "").startswith(f"{__name__}"):
        level += 1
        frame = frame.f_back
    return level


def _warn(old: str, new: str) -> None:
    frame = sys._getframe()
    warnings.warn(
        f"{old} is now {new}; use it under its new name.",
        DeprecationWarning,
        stacklevel=_caller(frame),
    )


def renamed_keywords(**old_to_new: str) -> Callable[[F], F]:
    """A function taking its old keyword arguments under their new names.

    Args:
        old_to_new: Each old keyword, as the new one it now is.

    Returns:
        The decorator.
    """

    def decorate(function: F) -> F:
        @functools.wraps(function)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            for old, new in old_to_new.items():
                if old in kwargs:
                    _warn(f"{function.__qualname__}({old}=)", f"{new}=")
                    kwargs[new] = kwargs.pop(old)
            return function(*args, **kwargs)

        return wrapper  # type: ignore[return-value]

    return decorate


class renamed_attribute:  # lower case: used where a property would be
    """An attribute under its old name, read and written as the new one.

    Held by the class under the old name: ``color = renamed_attribute("colour")``.

    Args:
        new: The attribute's new name.
    """

    def __init__(self, new: str) -> None:
        self.new = new
        self.old = new

    def __set_name__(self, owner: type, name: str) -> None:
        self.old = f"{owner.__name__}.{name}"

    def __get__(self, instance: Any, owner: Optional[type] = None) -> Any:
        if instance is None:
            return self
        _warn(self.old, f"{type(instance).__name__}.{self.new}")
        return getattr(instance, self.new)

    def __set__(self, instance: Any, value: Any) -> None:
        _warn(self.old, f"{type(instance).__name__}.{self.new}")
        setattr(instance, self.new, value)


def renamed_globals(module: str, old_to_new: Mapping[str, str]) -> Callable:
    """A module's ``__getattr__`` answering its old names as the new.

    Args:
        module: The module's name, ``__name__``.
        old_to_new: Each old name, as the new one it now is.

    Returns:
        The ``__getattr__``, for the module to hold.
    """
    import sys

    def __getattr__(name: str) -> Any:
        if name in old_to_new:
            new = old_to_new[name]
            _warn(f"{module}.{name}", f"{module}.{new}")
            return getattr(sys.modules[module], new)
        raise AttributeError(f"module {module!r} has no attribute {name!r}")

    return __getattr__


def moved_globals(module: str, to: str, names: Sequence[str]) -> Callable:
    """A module's ``__getattr__`` answering names moved to another module.

    The other module is imported only when an old name is asked for, by
    its name: a module moved up braidpy's areas is not imported from below.

    Args:
        module: The module's name, ``__name__``.
        to: The module the names are now in.
        names: The names moved.

    Returns:
        The ``__getattr__``, for the module to hold.
    """
    from importlib import import_module

    def __getattr__(name: str) -> Any:
        if name in names:
            _warn(f"{module}.{name}", f"{to}.{name}")
            return getattr(import_module(to), name)
        raise AttributeError(f"module {module!r} has no attribute {name!r}")

    return __getattr__


def moved_method(old: str, new: str, chain: bool = False) -> Callable:
    """A method moved out of its class to a function of another module, the
    object its first argument: answering under its old name, warning.

    The function's module is imported only when the method is called, by
    its name: a function moved up braidpy's areas is not imported from below.

    Args:
        old: The method's old name, as ``Kumihimo.animate``.
        new: The function, by its full name, as
            ``braidpy.visualization.disk_animation.animate_kumihimo``.
        chain: Whether the method gave back its object, to chain calls, as
            the old method did, whatever the function gives.

    Returns:
        The method, for the class to hold under its old name.
    """
    from importlib import import_module

    module, name = new.rsplit(".", 1)

    def method(self: Any, *args: Any, **kwargs: Any) -> Any:
        _warn(old, new)
        made = getattr(import_module(module), name)(self, *args, **kwargs)
        return self if chain else made

    method.__doc__ = f"Now :func:`{new}`; kept for a release, warning."
    return method


def moved_module(module: str, to: str) -> Callable:
    """A module's ``__getattr__`` answering every name as the module it moved
    to does, warning: the module kept at its old path, empty.

    Args:
        module: The old module's name, ``__name__``.
        to: The module's new name.

    Returns:
        The ``__getattr__``, for the old module to hold.
    """
    from importlib import import_module

    def __getattr__(name: str) -> Any:
        if name.startswith("__"):
            raise AttributeError(f"module {module!r} has no attribute {name!r}")
        found = getattr(import_module(to), name)
        _warn(f"{module}.{name}", f"{to}.{name}")
        return found

    return __getattr__
