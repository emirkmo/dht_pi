"""Proposed structural contract for an interchangeable acquisition backend."""

from typing import Protocol, TypeAlias

Response: TypeAlias = tuple[int, float | None, float | None]


class Driver(Protocol):
    def read(self, model: int, pin: int, /) -> Response: ...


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
