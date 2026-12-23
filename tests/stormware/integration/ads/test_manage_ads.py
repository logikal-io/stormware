from pathlib import Path
from runpy import run_path

from pytest import CaptureFixture
from pytest_mock import MockerFixture
from termcolor import colored

from stormware.ads.ma import main
from tests.stormware.integration.ads.test_ads.google_ads import EXISTING_CAMPAIGN

ADS_DIR = Path(__file__).parent / 'test_ads'


def test_init(tmp_path: Path) -> None:
    assert not main(['--ads-dir', str(tmp_path), 'init'])

    # Load written ads files
    campaigns = run_path(str(tmp_path / 'google_ads.py'))['ADS']
    assert EXISTING_CAMPAIGN in campaigns


def test_list(capteesys: CaptureFixture[str], mocker: MockerFixture) -> None:
    mocker.patch('termcolor.termcolor.can_colorize', return_value=True)
    assert not main(['--ads-dir', str(ADS_DIR), 'list'])
    output = capteesys.readouterr().out

    assert f'\n{colored("●", "green")} MindLab ' in output
    assert f'\n  {colored("●", "yellow")} MindLab ' in output
    assert f'\n{colored("+", "yellow")} New campaign ' in output
    assert f'\n{colored("✕", "red")} Hypercharge ' in output
