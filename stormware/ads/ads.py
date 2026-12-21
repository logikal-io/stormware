import json
import sys
from abc import ABC, abstractmethod
from collections.abc import Iterable, Sequence
from logging import getLogger
from pathlib import Path
from runpy import run_path
from textwrap import dedent

import black
from termcolor import colored

from stormware.ads.resource import Resource
from stormware.ads.utils import status_symbol

logger = getLogger(__name__)

PROVIDER_PATH = {
    'google': 'google_ads',
}


class Ads:
    def __init__(self, path: Path, providers: list[str], init: bool):
        # Load ads state
        self._state_path = path / 'state.json'
        self._state = self.load_state(init=init)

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

    def resource_names(self, provider: str) -> dict[str, str]:
        return self._state[provider]

    def load_state(self, init: bool) -> dict[str, dict[str, str]]:
        if not init and not self._state_path.is_file():
            raise RuntimeError(f'Ads state file "{self._state_path}" not found')
        if self._state_path.is_file():
            logger.info(f'Loading ads state from "{self._state_path}"')
            state = self._state_path.read_text(encoding='utf-8')
            return json.loads(state)  # type: ignore[no-any-return]
        return {}

    def update_state(self, provider: str, resource_names: dict[str, str]) -> None:
        logger.info(f'Updating ads state file "{self._state_path}"')
        self._state[provider] = resource_names
        self._state_path.write_text(json.dumps(self._state), encoding='utf-8')

    def read(self, provider: str) -> Sequence[Resource]:
        # Read ads file
        path = self._provider_path[provider]
        logger.info(f'Reading ads file "{path}"')
        resources: Sequence[Resource] = run_path(str(path))['ADS']

        # Update resource IDs from state
        resource_names = self.resource_names(provider)
        resource_ids = {name: resource_id for resource_id, name in resource_names.items()}
        seen_paths: set[str] = set()

        def add_resource_ids(resources: Sequence[Resource], prefix: str = '') -> None:
            for resource in resources:
                if (resource_path := f'{prefix}{resource.resource_name}') in seen_paths:
                    error = f'Duplicate resource name "{resource_path}" for provider "{provider}"'
                    raise RuntimeError(error)
                seen_paths.add(resource_path)
                resource.resource_id = resource_ids.get(resource_path)
                add_resource_ids(resource.children(), prefix=f'{resource_path}.')

        add_resource_ids(resources)
        return resources

    def write(self, provider: str, header: str, resources: Sequence[Resource]) -> None:
        # Get resource names
        def get_resource_names(
            resources: Sequence[Resource], names: dict[str, str] | None = None, prefix: str = '',
        ) -> dict[str, str]:
            names = names if names else {}
            for resource in resources:
                resource_path = f'{prefix}{resource.resource_name}'
                if not resource.resource_id:
                    error = f'Missing resource ID at "{resource_path}" for provider "{provider}"'
                    raise RuntimeError(error)
                names[resource.resource_id] = resource_path
                names.update(get_resource_names(
                    resources=resource.children(), names=names, prefix=f'{resource_path}.',
                ))
            return names

        resource_names = get_resource_names(resources=resources)

        # Check duplicate resource names
        seen_paths: set[str] = set()
        for resource_path in resource_names.values():
            if resource_path in seen_paths:
                error = f'Duplicate resource name "{resource_path}" for provider "{provider}"'
                raise RuntimeError(error)
            seen_paths.add(resource_path)

        # Write ads file
        path = self._provider_path[provider]
        logger.info(f'Writing ads file "{path}"')
        mode = black.Mode(line_length=99, string_normalization=False, preview=True)
        source = black.format_str(f'{dedent(header)}\nADS = {resources!r}\n', mode=mode)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.unlink(missing_ok=True)
        path.write_text(source, encoding='utf-8')

        # Update state
        self.update_state(provider=provider, resource_names=resource_names)


class AdsManager(ABC):
    @abstractmethod
    def ads_header(self) -> str:
        ...

    @abstractmethod
    def ads_resources(self, names: dict[str, str] | None = None) -> Sequence[Resource]:
        ...

    def list(self, ads: Sequence[Resource], names: dict[str, str]) -> None:
        self._print_rows(actual=self.ads_resources(names=names), expected=ads)

    def _print_rows(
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
            self._print_rows(actual_children, expected_children, indent=indent + '  ')
        if all_ids and not indent:
            print()
