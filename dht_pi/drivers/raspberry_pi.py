from functools import cache
from importlib import import_module
from typing import cast

from ..types.interfaces import Driver


@cache
def pi_driver() -> Driver:
    """Load the hardware extension only when a Pi reading is requested."""
    return cast(Driver, import_module("..Raspberry_Pi_Driver", __package__))
