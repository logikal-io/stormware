from collections.abc import Sequence
from pathlib import Path

from pytest import raises
from pytest_mock import MockerFixture

from stormware.ads.ads import Ads
from stormware.ads.resource import Resource


class StubResource(Resource):
    def children(self) -> Sequence[Resource]:
        return []


def test_missing_state_file(tmp_path: Path) -> None:
    with raises(RuntimeError, match=r'Ads state file.*not found'):
        Ads(tmp_path, providers=['google'], init=False)


def test_missing_provider_file(tmp_path: Path) -> None:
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


def test_read_errors(tmp_path: Path, mocker: MockerFixture) -> None:
    ads = Ads(tmp_path, providers=['google'], init=True)
    ads.update_state('google', {})

    # Duplicate resource name
    resources = [StubResource(resource_name='campaign') for _ in range(2)]
    mocker.patch('stormware.ads.ads.run_path', return_value={'ADS': resources})
    with raises(RuntimeError, match='Duplicate resource name'):
        ads.read('google')


def test_write_errors(tmp_path: Path) -> None:
    ads = Ads(tmp_path, providers=['google'], init=True)

    # Missing resource ID
    resources = [StubResource(resource_name='campaign')]
    with raises(RuntimeError, match='Missing resource ID'):
        ads.write('google', header='', resources=resources)

    # Duplicate resource name
    resources = [
        StubResource(resource_name='campaign', resource_id=str(resource_id))
        for resource_id in range(2)
    ]
    with raises(RuntimeError, match='Duplicate resource name'):
        ads.write('google', header='', resources=resources)
