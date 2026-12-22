"""
Google Ads API connector.
"""
# Documentation: https://developers.google.com/google-ads/api
from collections import defaultdict
from collections.abc import Iterator, Sequence
from logging import getLogger

import pandas as pd
from google.ads.googleads.client import GoogleAdsClient
from google.protobuf.json_format import MessageToDict
from google.protobuf.message import Message
from logikal_utils.project import tool_config

from stormware.ads.ads import AdsManager
from stormware.ads.resource import Resource
from stormware.client_manager import ClientManager
from stormware.google.ads.resources import (
    Assets, Call, Callout, SearchAd, SearchAdGroup, SearchCampaign, Sitelink, StructuredSnippet,
    WhatsAppMessage,
)
from stormware.google.auth import GCPAuth
from stormware.google.connector import Connector

logger = getLogger(__name__)


class GoogleAds(Connector, ClientManager[GoogleAdsClient], AdsManager):
    SCOPES = ['https://www.googleapis.com/auth/adwords']

    def __init__(
        self,
        *,
        customer_id: str | None = None,
        login_customer_id: str | None = None,
        organization: str | None = None,
        project: str | None = None,
        auth: GCPAuth | None = None,
    ):
        """
        Google Ads connector.

        Must be used with a context manager.

        Args:
            customer_id: The Google Ads customer ID to use. Defaults to the ``ads_customer_id``
                value in ``pyproject.toml`` under the ``tool.stormware.google`` section.
            login_customer_id: The Google Ads manager account ID to use for authentication.
            organization: The organization to use for authentication.
            project: The project to use for authentication.
            auth: The Google Cloud Platform authentication manager to use. Defaults to
                creating one using the optional ``ads_oauth_user_email`` value in
                ``pyproject.toml`` under the ``tool.stormware.google`` section.

        """
        super().__init__()
        self._customer_id = customer_id
        self.login_customer_id = login_customer_id
        config = tool_config('stormware').get('google', {})
        self.auth = auth or GCPAuth(
            organization=organization,
            project=project,
            oauth_user_email=config.get('ads_oauth_user_email'),
        )

    def create_client(self) -> GoogleAdsClient:
        return GoogleAdsClient(
            credentials=self.auth.credentials(scopes=self.SCOPES),
            developer_token='',  # nosec: empty string; temporary, can be removed in google-ads>=32
            login_customer_id=self.login_customer_id,
            use_cloud_org_for_api_access=True,  # temporary, can be removed in google-ads>=32
        ).get_service('GoogleAdsService')

    def customer_id(self, customer_id: str | None = None) -> str:
        config = tool_config('stormware').get('google', {})
        if not (customer_id := customer_id or self._customer_id or config.get('ads_customer_id')):
            raise ValueError('You must specify the customer ID')
        return customer_id

    def customer_id_normalized(self, customer_id: str | None = None) -> str:
        return self.customer_id(customer_id=customer_id).replace('-', '')

    def report(self, query: str, customer_id: str | None = None) -> pd.DataFrame:
        """
        Return a Google Ads report.

        Args:
            query: The Google Ads Query Language query to execute.
            customer_id: The Google Ads customer ID to use.

        **Documentation**

        * Query reference: https://developers.google.com/google-ads/api/docs/query/overview
        * Metrics reference: https://developers.google.com/google-ads/api/fields

        =========== ==========================================================================
        Entity      Link
        =========== ==========================================================================
        Campaigns   https://developers.google.com/google-ads/api/reference/rpc/latest/Campaign
        Ad groups   https://developers.google.com/google-ads/api/reference/rpc/latest/AdGroup
        Ads         https://developers.google.com/google-ads/api/reference/rpc/latest/Ad
        Metrics     https://developers.google.com/google-ads/api/reference/rpc/latest/Metrics
        Segments    https://developers.google.com/google-ads/api/reference/rpc/latest/Segments
        =========== ==========================================================================

        """
        logger.info('Loading Google Ads report')
        data = pd.json_normalize(
            MessageToDict(row, preserving_proto_field_name=True)
            for row in self._search_query_rows(query=query, customer_id=customer_id)
        )
        return data.convert_dtypes()

    def _search_query_rows(self, query: str, customer_id: str | None = None) -> Iterator[Message]:
        customer_id = self.customer_id_normalized(customer_id=customer_id)
        for batch in self.client.search_stream(customer_id=customer_id, query=query):
            yield from batch.results

    def search_ads(
        self, names: dict[str, str] | None = None, customer_id: str | None = None,
    ) -> dict[str, list[SearchAd]]:
        """
        Return Google Ads responsive search ads, grouped by ad group resource ID.
        """
        logger.info('Loading Google Ads search ads')
        query = """
            SELECT ad_group_ad.resource_name,
                   ad_group_ad.ad_group,
                   ad_group_ad.ad.final_urls,
                   ad_group_ad.ad.final_mobile_urls,
                   ad_group_ad.ad.responsive_search_ad.headlines,
                   ad_group_ad.ad.responsive_search_ad.descriptions
            FROM ad_group_ad
            WHERE campaign.advertising_channel_type = 'SEARCH'
              AND ad_group_ad.ad.type = 'RESPONSIVE_SEARCH_AD'
              AND ad_group_ad.status != 'REMOVED'
        """
        ads: dict[str, list[SearchAd]] = defaultdict(list)
        for row in self._search_query_rows(query=query, customer_id=customer_id):
            ad = SearchAd.from_message(row.ad_group_ad, names=names)
            ads[row.ad_group_ad.ad_group].append(ad)
        return dict(ads)

    def search_keywords(self, customer_id: str | None = None) -> dict[str, list[str]]:
        """
        Return search keywords, grouped by ad group resource ID.
        """
        logger.info('Loading Google Ads search keywords')
        query = """
            SELECT ad_group_criterion.ad_group,
                   ad_group_criterion.keyword.text,
                   ad_group_criterion.keyword.match_type,
                   ad_group_criterion.negative
            FROM ad_group_criterion
            WHERE campaign.advertising_channel_type = 'SEARCH'
              AND ad_group_criterion.type = 'KEYWORD'
              AND ad_group_criterion.status != 'REMOVED'
        """
        formats = {'BROAD': '{}', 'PHRASE': '"{}"', 'EXACT': '[{}]'}
        keywords: dict[str, list[str]] = defaultdict(list)
        for row in self._search_query_rows(query=query, customer_id=customer_id):
            criterion = row.ad_group_criterion
            keyword = MessageToDict(criterion.keyword, preserving_proto_field_name=True)
            text = formats[keyword['match_type']].format(keyword['text'])
            keywords[criterion.ad_group].append(f'-{text}' if criterion.negative else text)
        return dict(keywords)

    def search_ad_groups(
        self, names: dict[str, str] | None = None, customer_id: str | None = None,
    ) -> dict[str, list[SearchAdGroup]]:
        """
        Return Google Ads search ad groups, grouped by campaign resource ID.
        """
        logger.info('Loading Google Ads search ad groups')
        search_ads = self.search_ads(customer_id=customer_id, names=names)
        search_keywords = self.search_keywords(customer_id=customer_id)
        query = """
            SELECT ad_group.name,
                   ad_group.resource_name,
                   ad_group.campaign
            FROM ad_group
            WHERE campaign.advertising_channel_type = 'SEARCH' AND ad_group.status != 'REMOVED'
        """
        ad_groups: dict[str, list[SearchAdGroup]] = defaultdict(list)
        for row in self._search_query_rows(query=query, customer_id=customer_id):
            resource_id = row.ad_group.resource_name
            ad_group = SearchAdGroup.from_message(
                row.ad_group,
                names=names,
                ads=search_ads.get(resource_id, []),
                keywords=search_keywords.get(resource_id, []),
            )
            ad_groups[row.ad_group.campaign].append(ad_group)

        return dict(ad_groups)

    def search_campaign_assets(self, customer_id: str | None = None) -> dict[str, Assets]:
        """
        Return Google Ads search campaign assets, grouped by campaign resource ID.
        """
        query = """
            SELECT campaign_asset.campaign,
                   asset.final_urls,
                   asset.final_mobile_urls,
                   asset.sitelink_asset.link_text,
                   asset.sitelink_asset.description1,
                   asset.sitelink_asset.description2,
                   asset.callout_asset.callout_text,
                   asset.structured_snippet_asset.header,
                   asset.structured_snippet_asset.values,
                   asset.call_asset.country_code,
                   asset.call_asset.phone_number,
                   asset.business_message_asset.whatsapp_info.country_code,
                   asset.business_message_asset.whatsapp_info.phone_number,
                   asset.business_message_asset.starter_message,
                   asset.business_message_asset.call_to_action.call_to_action_selection,
                   asset.business_message_asset.call_to_action.call_to_action_description
            FROM campaign_asset
            WHERE campaign_asset.field_type IN (
                'SITELINK', 'CALLOUT', 'STRUCTURED_SNIPPET', 'CALL', 'BUSINESS_MESSAGE'
            )
              AND campaign_asset.source = 'ADVERTISER'
              AND campaign_asset.status != 'REMOVED'
        """
        logger.info('Loading Google Ads search campaign assets')
        assets: dict[str, Assets] = defaultdict(Assets)
        for row in self._search_query_rows(query=query, customer_id=customer_id):
            campaign_assets = assets[row.campaign_asset.campaign]
            if row.asset.HasField('sitelink_asset'):
                campaign_assets.sitelinks.append(Sitelink.from_message(row.asset))
            elif row.asset.HasField('callout_asset'):
                campaign_assets.callouts.append(Callout.from_message(row.asset))
            elif row.asset.HasField('structured_snippet_asset'):
                structured_snippet = StructuredSnippet.from_message(row.asset)
                campaign_assets.structured_snippets.append(structured_snippet)
            elif row.asset.HasField('call_asset'):
                campaign_assets.calls.append(Call.from_message(row.asset))
            elif row.asset.business_message_asset.HasField('whatsapp_info'):
                campaign_assets.whatsapp_messages.append(WhatsAppMessage.from_message(row.asset))
        return dict(assets)

    def search_campaigns(
        self, names: dict[str, str] | None = None, customer_id: str | None = None
    ) -> list[SearchCampaign]:
        """
        Return Google Ads search campaigns.
        """
        logger.info('Loading Google Ads search campaigns')
        search_ad_groups = self.search_ad_groups(names=names, customer_id=customer_id)
        search_campaign_assets = self.search_campaign_assets(customer_id=customer_id)
        query = """
            SELECT campaign.name,
                   campaign.resource_name,
                   campaign_budget.amount_micros,
                   campaign_budget.total_amount_micros,
                   customer.currency_code
            FROM campaign
            WHERE campaign.advertising_channel_type = 'SEARCH' AND campaign.status != 'REMOVED'
        """
        campaigns: list[SearchCampaign] = []
        for row in self._search_query_rows(query=query, customer_id=customer_id):
            campaign_id = row.campaign.resource_name
            assets = search_campaign_assets.get(campaign_id, Assets())
            campaign = SearchCampaign.from_message(
                row,
                assets=assets,
                ad_groups=search_ad_groups.get(campaign_id, []),
                names=names,
            )
            campaigns.append(campaign)
        return campaigns

    @staticmethod
    def ads_header() -> str:  # pylint: disable=arguments-differ
        return """
            from stormware.google.ads.resources import (
                Budget, Call, Callout, Description, Headline, SearchAd, SearchAdGroup,
                SearchCampaign, Sitelink, StructuredSnippet, WhatsAppMessage,
            )
        """

    def ads_resources(self, names: dict[str, str] | None = None) -> Sequence[Resource]:
        return self.search_campaigns(names=names)
