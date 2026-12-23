from collections.abc import Iterator

from ..types.interfaces import Response


class ScriptedDriver:
    """Return responses in order and record each (model, pin) request.

    Reading past the last response raises AssertionError.
    """

    def __init__(self, *responses: Response) -> None:
        self.responses: Iterator[Response] = iter(responses)
        self.requests: list[tuple[int, int]] = []

    def read(self, model: int, pin: int, /) -> Response:
        self.requests.append((model, pin))
        try:
            return next(self.responses)
        except StopIteration:
            raise AssertionError(f"Unexpected acquisition: {self.requests}") from None
