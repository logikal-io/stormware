from termcolor import colored

from stormware.ads.resource import Resource


def status_symbol(actual: Resource | None, expected: Resource | None) -> str:
    if actual and not expected:  # to be removed
        return colored('✕', 'red')
    if not actual and expected:  # to be added
        return colored('+', 'yellow')
    if actual and expected and actual != expected:  # to be changed
        return colored('●', 'yellow')
    return colored('●', 'green')  # up to date
