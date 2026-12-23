from collections.abc import Sequence
from dataclasses import dataclass
from operator import lt

from google.ads.googleads.client import GoogleAdsClient
from google.auth.credentials import AnonymousCredentials
from pytest import raises
from pytest_mock import MockerFixture

from stormware.ads.resource import Resource
from stormware.google.ads import GoogleAds
from stormware.google.ads.resources import Location, RadiusTarget, Targeting


class StubResource(Resource):
    def children(self) -> Sequence[Resource]:
        return []


@dataclass(kw_only=True)
class StubCampaign(StubResource):
    targeting: Targeting


def location(geo_id: str | None = None) -> Location:
    return Location(
        location_type='Country',
        name='Switzerland',
        canonical_name='Switzerland',
        country_code='CH',
        geo_id=geo_id,
    )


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


def test_state_missing_geo_id() -> None:
    with raises(RuntimeError, match='Missing geo ID'):
        GoogleAds().ads_state([StubCampaign(
            resource_name='test',
            resource_id='campaign/1',
            targeting=Targeting(include_locations=[location()]),
        )])


def test_state_ambiguous_geo_id() -> None:
    with raises(RuntimeError, match='Ambiguous geo ID'):
        GoogleAds().ads_state([StubCampaign(
            resource_name='test',
            resource_id='campaign/1',
            targeting=Targeting(include_locations=[location(geo_id='1'), location(geo_id='2')]),
        )])


def test_location_comparison_error() -> None:
    test_location = location()
    other = 'Switzerland'
    assert test_location != other
    with raises(TypeError):
        lt(test_location, other)


def test_radius_unknown_unit() -> None:
    client = GoogleAdsClient(
        credentials=AnonymousCredentials(),  # type: ignore[no-untyped-call]
        developer_token='',  # nosec: test client
        use_proto_plus=False,
    )
    message = client.get_type('ProximityInfo')
    message.radius_units = client.enums.ProximityRadiusUnitsEnum.UNKNOWN
    with raises(ValueError, match="Unsupported proximity radius unit: 'UNKNOWN'"):
        RadiusTarget.from_message(message)
