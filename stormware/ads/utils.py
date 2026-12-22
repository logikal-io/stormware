from dataclasses import dataclass, fields
from decimal import Decimal

from termcolor import colored

from stormware.ads.resource import Resource

EMPTY_DEFAULT_TYPES = [str, bytes, list, dict, set, tuple, frozenset]


@dataclass(repr=False)
class CompactDataclass:
    def __repr__(self) -> str:
        args = []
        for spec in fields(self):
            if not spec.repr:
                continue
            value = getattr(self, spec.name)
            value_type = type(value)
            is_empty = value_type in EMPTY_DEFAULT_TYPES and not value
            default_factory: object = spec.default_factory
            if is_empty and (default_factory is value_type or spec.default == value):
                continue
            if isinstance(value, Decimal):
                value = str(value)
            args.append(f'{spec.name}={value!r}')
        return f'{type(self).__name__}({", ".join(args)})'


def status_symbol(actual: Resource | None, expected: Resource | None) -> str:
    if actual and not expected:  # to be removed
        return colored('✕', 'red')
    if not actual and expected:  # to be added
        return colored('+', 'yellow')
    if actual and expected and actual != expected:  # to be changed
        return colored('●', 'yellow')
    return colored('●', 'green')  # up to date
