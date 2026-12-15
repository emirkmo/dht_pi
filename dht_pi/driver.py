"""Drivers supply status, relative humidity and temperature, in that order."""

from functools import cache
from importlib import import_module
from typing import Protocol, cast

Response = tuple[int, float | None, float | None]


class Driver(Protocol):
    def read(self, model: int, pin: int, /) -> Response: ...


@cache
def pi_driver() -> Driver:
    """Load the hardware extension only when a Pi reading is requested."""
    return cast(Driver, import_module(".Raspberry_Pi_Driver", __package__))
