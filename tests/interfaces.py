"""Capabilities used by the acceptance examples. No implementation inheritance."""

from collections.abc import Iterator
from typing import Protocol


class ReadingInterface(Protocol):
    @property
    def humidity(self) -> float | None: ...

    @property
    def temperature(self) -> float | None: ...

    def __iter__(self) -> Iterator[float | None]: ...


class SensorInterface(Protocol):
    @property
    def pin(self) -> int: ...

    @property
    def sensor(self) -> object: ...

    def read(self) -> ReadingInterface: ...

    def read_retry(
        self, *, retries: int = ..., delay_seconds: float = ...
    ) -> ReadingInterface: ...
