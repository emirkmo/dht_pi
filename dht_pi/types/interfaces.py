"""Structural types for applications that consume readings and sensors."""

from collections.abc import Iterator
from typing import Protocol

from ..retry import RetryConfig


# Drivers return status, relative humidity and temperature, in that order.
Response = tuple[int, float | None, float | None]


class Driver(Protocol):
    def read(self, model: int, pin: int, /) -> Response: ...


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
    def sensor(self) -> int: ...

    def read(self) -> ReadingInterface: ...

    def read_retry(
        self,
        *,
        retries: int = ...,
        delay_seconds: int | float = ...,
        config: RetryConfig | None = ...,
    ) -> ReadingInterface: ...
