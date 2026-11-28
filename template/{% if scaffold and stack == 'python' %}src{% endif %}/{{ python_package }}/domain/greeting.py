"""The rules of the service. This package imports the standard library only."""

from dataclasses import dataclass


class EmptyGreeting(ValueError):
    """The greeting has no text."""


@dataclass(frozen=True)
class Greeting:
    text: str

    def __post_init__(self) -> None:
        if not self.text.strip():
            raise EmptyGreeting("greeting is empty")
