from dataclasses import replace

import pandas
from pandas.testing import assert_frame_equal

from stormware.google.ads import GoogleAds
from tests.stormware.integration.ads.test_ads.google_ads import (
    COUNTRY_SWITZERLAND, COUNTRY_UNITED_KINGDOM, EXISTING_CAMPAIGN,
)


def test_report(google_ads: GoogleAds) -> None:
    report = google_ads.report("""
        SELECT
            campaign.id,
            campaign.name,
            metrics.impressions,
            metrics.clicks
        FROM campaign
        WHERE segments.date = '2026-06-26' AND campaign.name = 'MindLab'
    """)
    expected = pandas.DataFrame({
        'campaign.resource_name': ['customers/2288340350/campaigns/23970238275'],
        'campaign.name': ['MindLab'],
        'campaign.id': ['23970238275'],
        'metrics.clicks': ['19'],
        'metrics.impressions': ['292'],
    })
    assert_frame_equal(report, expected.convert_dtypes())


def test_empty_report(google_ads: GoogleAds) -> None:
    report = google_ads.report("""
        SELECT campaign.name, metrics.impressions
        FROM campaign
        WHERE campaign.name = 'non-existent'
    """)
    assert_frame_equal(report, pandas.DataFrame())


def test_campaigns(google_ads: GoogleAds) -> None:
    campaigns = google_ads.search_campaigns()
    resource_id = 'customers/2288340350/campaigns/23970238275'
    ch_geo_id = 'geoTargetConstants/2756'
    uk_geo_id = 'geoTargetConstants/2826'
    assert EXISTING_CAMPAIGN.targeting is not None
    targeting = replace(
        EXISTING_CAMPAIGN.targeting,
        include_locations=[
            replace(COUNTRY_SWITZERLAND, geo_id=ch_geo_id),
            replace(COUNTRY_UNITED_KINGDOM, geo_id=uk_geo_id),
        ],
    )
    assert replace(EXISTING_CAMPAIGN, resource_id=resource_id, targeting=targeting) in campaigns
