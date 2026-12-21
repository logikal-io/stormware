from pytest import raises
from pytest_mock import MockerFixture

from stormware.google.ads import GoogleAds


def test_missing_customer_id(mocker: MockerFixture) -> None:
    mocker.patch('stormware.google.ads.ads.tool_config', return_value={})
    mocker.patch.object(GoogleAds, 'create_client')
    with GoogleAds() as google_ads:
        with raises(ValueError, match='specify the customer ID'):
            google_ads.report(query='')
