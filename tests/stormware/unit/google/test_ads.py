from collections.abc import Sequence

from pytest import raises
from pytest_mock import MockerFixture

from stormware.ads.resource import Resource
from stormware.google.ads import GoogleAds


class StubResource(Resource):
    def children(self) -> Sequence[Resource]:
        return []


def test_missing_customer_id(mocker: MockerFixture) -> None:
    mocker.patch('stormware.google.ads.ads.tool_config', return_value={})
    mocker.patch.object(GoogleAds, 'create_client')
    with GoogleAds() as google_ads:
        with raises(ValueError, match='specify the customer ID'):
            google_ads.report(query='')


def test_list_errors() -> None:
    with raises(RuntimeError, match='Duplicate resource name'):
        GoogleAds().list(
            resources=[StubResource(resource_name='test') for _ in range(2)],
            state={'resource_id_names': {}, 'geo_id_locations': {}},
        )


def test_state_missing_resource_id() -> None:
    with raises(RuntimeError, match='Missing resource ID'):
        GoogleAds().ads_state(resources=[StubResource(resource_name='test')])


def test_state_duplicate_resource_name() -> None:
    with raises(RuntimeError, match='Duplicate resource name'):
        GoogleAds().ads_state([
            StubResource(resource_name='test', resource_id=str(resource_id))
            for resource_id in range(2)
        ])
