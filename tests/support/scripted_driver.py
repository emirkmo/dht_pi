from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from dht_pi.driver import Response


class ScriptedDriver:
    """A consumer-supplied driver with its own device history."""

    def __init__(self, *responses: Response):
        self.responses = iter(responses)
        self.requests: list[tuple[int, int]] = []

    def read(self, model: int, pin: int, /) -> Response:
        self.requests.append((model, pin))
        try:
            return next(self.responses)
        except StopIteration:
            raise AssertionError(f"Unexpected acquisition: {self.requests}") from None
