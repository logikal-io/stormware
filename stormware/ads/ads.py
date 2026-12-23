import json
import sys
from abc import ABC, abstractmethod
from collections.abc import Iterable, Sequence
from logging import getLogger
from pathlib import Path
from runpy import run_path
from textwrap import dedent
from typing import Any

import black
from termcolor import colored

from stormware.ads.resource import Resource
from stormware.ads.utils import status_symbol

logger = getLogger(__name__)

PROVIDER_PATH = {
    'google': 'google_ads',
}

ProviderState = dict[str, Any]


class Ads:
    def __init__(self, path: Path, providers: list[str], init: bool):
        # Load ads state
        self._state_path = path / 'state.json'
        self._state = self._load_state(init=init)

        # Check and set provider paths
        self._provider_path = {}
        for provider in providers:
            provider_path = (path / PROVIDER_PATH[provider]).with_suffix('.py')
            self._provider_path[provider] = provider_path

            if not init and not provider_path.is_file():
                raise RuntimeError(f'Ads file "{provider_path}" not found')

            if init and provider_path.exists():
                if not sys.stdin.isatty():
                    raise RuntimeError(
                        f'Ads file "{provider_path}" already exists '
                        'and this is not an interactive session'
                    )
                message = f'Ads file "{provider_path}" already exists! Overwrite?'
                print(colored(f'\n{message}', 'red', attrs=['bold']))
                prompt = colored('>', 'red', attrs=['bold'])
                response = input(f'{prompt} Type "yes" to overwrite or press "enter" to cancel: ')
                if response != 'yes':
                    raise RuntimeError('Ads file overwrite canceled')
                print()

    def _load_state(self, init: bool) -> dict[str, ProviderState]:
        if not init and not self._state_path.is_file():
            raise RuntimeError(f'Ads state file "{self._state_path}" not found')
        if self._state_path.is_file():
            logger.info(f'Loading ads state from "{self._state_path}"')
            state = self._state_path.read_text(encoding='utf-8')
            return json.loads(state)  # type: ignore[no-any-return]
        return {}

    def provider_state(self, provider: str) -> ProviderState:
        return self._state[provider]

    def provider_resources(self, provider: str) -> Sequence[Resource]:
        path = self._provider_path[provider]
        logger.info(f'Reading ads file "{path}"')
        resources: Sequence[Resource] = run_path(str(path))['ADS']
        return resources

    def update_provider_resources(
        self,
        provider: str,
        header: str,
        resources: Sequence[Resource],
        state: ProviderState,
    ) -> None:
        # Update ads file
        ads_path = self._provider_path[provider]
        logger.info(f'Updating ads file "{ads_path}"')
        mode = black.Mode(line_length=99, string_normalization=False, preview=True)
        source = black.format_str(f'{dedent(header)}\nADS = {resources!r}\n', mode=mode)
        ads_path.parent.mkdir(parents=True, exist_ok=True)
        ads_path.unlink(missing_ok=True)
        ads_path.write_text(source, encoding='utf-8')

        # Update state file
        logger.info(f'Updating ads state file "{self._state_path}"')
        self._state[provider] = state
        self._state_path.write_text(json.dumps(self._state, indent=2), encoding='utf-8')


class AdsManager(ABC):
    @abstractmethod
    def ads_header(self) -> str:
        ...

    @abstractmethod
    def ads_resources(self, resource_id_names: dict[str, str] | None = None) -> Sequence[Resource]:
        ...

    @abstractmethod
    def ads_state(self, resources: Sequence[Resource]) -> ProviderState:
        ...

    @abstractmethod
    def list(self, resources: Sequence[Resource], state: ProviderState) -> None:
        ...

    def print_rows(
        self,
        actual: Iterable[Resource],
        expected: Iterable[Resource],
        indent: str = '',
    ) -> None:
        actual_by_id = {resource.resource_id: resource for resource in actual}
        expected_by_id = {resource.resource_id: resource for resource in expected}
        all_ids = actual_by_id | expected_by_id
        for resource_id, resource in all_ids.items():
            actual_resource = actual_by_id.get(resource_id)
            actual_children = actual_resource.children() if actual_resource else []
            expected_resource = expected_by_id.get(resource_id)
            expected_children = expected_resource.children() if expected_resource else []
            status = status_symbol(actual=actual_resource, expected=expected_resource)
            print(f'{indent or '\n'}{status} {actual_resource or resource}')
            self.print_rows(
                actual=actual_children,
                expected=expected_children,
                indent=indent + '  ',
            )
        if all_ids and not indent:
            print()
