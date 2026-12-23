"""
Manage ads.
"""
import argparse
import logging
import sys
from collections.abc import Sequence
from importlib import import_module
from pathlib import Path
from typing import Any

from termcolor import colored

from stormware.ads.ads import Ads

logger = logging.getLogger(__name__)

PROVIDERS = {
    'google': 'stormware.google.ads.GoogleAds',
}


def import_class(name: str) -> Any:
    module_name, class_name = name.rsplit('.', 1)
    return getattr(import_module(module_name), class_name)


def main(args: Sequence[str] = tuple(sys.argv[1:])) -> int:
    logging.basicConfig(level=logging.INFO, format='%(message)s')

    # Parse command-line arguments
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ads-dir', type=Path, default=Path('ads'), help='ads directory')
    parser.add_argument('action', nargs='?', choices=['init', 'list'], default='list')
    parser.add_argument('provider', nargs='*', choices=PROVIDERS.keys())
    options = parser.parse_args(args)

    init = options.action == 'init'
    providers = options.provider or list(PROVIDERS)

    # Execute action
    ads = Ads(path=options.ads_dir, providers=providers, init=init)

    for provider in providers:
        ads_manager_class = import_class(PROVIDERS[provider])
        provider_str = colored(provider, 'yellow', attrs=['bold'])

        if init:
            logger.info(f'Initializing provider {provider_str}')
            with ads_manager_class() as ads_manager:
                header = ads_manager.ads_header()
                resources = ads_manager.ads_resources()
                state = ads_manager.ads_state(resources)
            ads.update_provider_resources(
                provider=provider,
                header=header,
                resources=resources,
                state=state,
            )
        else:
            logger.info(f'Listing ads for provider {provider_str}')
            with ads_manager_class() as ads_manager:
                ads_manager.list(
                    resources=ads.provider_resources(provider),
                    state=ads.provider_state(provider),
                )

    return 0
