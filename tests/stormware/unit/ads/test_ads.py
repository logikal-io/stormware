from pathlib import Path

from pytest import raises
from pytest_mock import MockerFixture

from stormware.ads.ads import Ads


def test_missing_ads_state_file(tmp_path: Path) -> None:
    with raises(RuntimeError, match=r'Ads state file.*not found'):
        Ads(tmp_path, providers=['google'], init=False)


def test_missing_ads_file(tmp_path: Path) -> None:
    (tmp_path / 'state.json').write_text('{"google": {}}', encoding='utf-8')
    with raises(RuntimeError, match=r'Ads file.*not found'):
        Ads(tmp_path, providers=['google'], init=False)


def test_init_overwrite(tmp_path: Path, mocker: MockerFixture) -> None:
    (tmp_path / 'google_ads.py').write_text('ADS = []\n', encoding='utf-8')
    is_tty = mocker.patch('stormware.ads.ads.sys.stdin.isatty')
    is_tty.return_value = False
    with raises(RuntimeError, match='already exists and this is not an interactive session'):
        Ads(tmp_path, providers=['google'], init=True)

    mocker.patch('builtins.input', return_value='')
    is_tty.return_value = True
    with raises(RuntimeError, match='overwrite canceled'):
        Ads(tmp_path, providers=['google'], init=True)

    mocker.patch('builtins.input', return_value='yes')
    Ads(tmp_path, providers=['google'], init=True)  # does not raise an error
