from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Literal, Self

from google.protobuf.json_format import MessageToDict
from google.protobuf.message import Message

from stormware.ads.resource import Resource


def _message_field(message: Message, field_name: str, default: Any = None) -> Any:
    return MessageToDict(message, preserving_proto_field_name=True).get(field_name, default)


@dataclass
class Headline:
    text: str
    pinned_to: int | None = field(default=None, kw_only=True)

    @classmethod
    def from_message(cls, message: Message) -> Self:
        pinned_field = _message_field(message, 'pinned_field')
        pinned_to = {'HEADLINE_1': 1, 'HEADLINE_2': 2, 'HEADLINE_3': 3}.get(pinned_field)
        return cls(message.text, pinned_to=pinned_to)


@dataclass
class Description:
    text: str
    pinned_to: int | None = field(default=None, kw_only=True)

    @classmethod
    def from_message(cls, message: Message) -> Self:
        pinned_field = _message_field(message, 'pinned_field')
        pinned_to = {'DESCRIPTION_1': 1, 'DESCRIPTION_2': 2}.get(pinned_field)
        return cls(message.text, pinned_to=pinned_to)


@dataclass(kw_only=True)
class SearchAd(Resource):
    headlines: list[Headline]
    descriptions: list[Description]
    urls: list[str]
    mobile_urls: list[str]

    def __str__(self) -> str:
        return f'{self.headlines[0].text} {super().__str__()}'

    def children(self) -> list[Resource]:
        return []

    @classmethod
    def from_message(cls, message: Message, *, names: dict[str, str] | None = None) -> Self:
        ad = message.ad.responsive_search_ad
        headlines = [Headline.from_message(message) for message in ad.headlines]
        name = cls.normalized_name(message.resource_name, name=headlines[0].text, names=names)
        return cls(
            resource_name=name,
            resource_id=message.resource_name,
            headlines=headlines,
            descriptions=[Description.from_message(message) for message in ad.descriptions],
            urls=list(message.ad.final_urls),
            mobile_urls=list(message.ad.final_mobile_urls),
        )


@dataclass(kw_only=True)
class SearchAdGroup(Resource):
    name: str
    keywords: list[str]
    ads: list[SearchAd] = field(compare=False)

    def __post_init__(self) -> None:
        self.keywords = sorted(set(self.keywords))

    def __str__(self) -> str:
        return f'{self.name} {super().__str__()}'

    def children(self) -> list[SearchAd]:
        return self.ads

    @classmethod
    def from_message(
        cls,
        message: Message,
        *,
        keywords: list[str],
        ads: list[SearchAd],
        names: dict[str, str] | None = None,
    ) -> Self:
        name = cls.normalized_name(message.resource_name, name=message.name, names=names)
        return cls(
            resource_name=name,
            resource_id=message.resource_name,
            name=message.name,
            keywords=keywords,
            ads=ads,
        )


@dataclass(kw_only=True)
class Budget:
    amount: Decimal
    currency_code: str
    period: Literal['daily', 'total']

    def __init__(
        self,
        *,
        amount: str | Decimal,
        currency_code: str,
        period: Literal['daily', 'total'],
    ) -> None:
        self.amount = Decimal(amount)
        self.currency_code = currency_code
        self.period = period

    def __repr__(self) -> str:
        return (
            f'Budget(amount={str(self.amount)!r}, currency_code={self.currency_code!r}, '
            f'period={self.period!r})'
        )

    @classmethod
    def from_message(cls, message: Message) -> Self:
        budget = message.campaign_budget
        is_total = budget.HasField('total_amount_micros')
        amount_micros = budget.total_amount_micros if is_total else budget.amount_micros
        return cls(
            amount=Decimal(amount_micros).scaleb(-6).quantize(Decimal('0.01')),
            currency_code=message.customer.currency_code,
            period='total' if is_total else 'daily',
        )


@dataclass(kw_only=True, order=True)
class Sitelink:
    text: str
    urls: list[str]
    mobile_urls: list[str] = field(default_factory=list)
    descriptions: list[str] = field(default_factory=list)

    def __repr__(self) -> str:
        args = [f'text={self.text!r}', f'urls={self.urls!r}']
        if self.mobile_urls:
            args.append(f'mobile_urls={self.mobile_urls!r}')
        if self.descriptions:
            args.append(f'descriptions={self.descriptions!r}')
        return f'Sitelink({", ".join(args)})'

    @classmethod
    def from_message(cls, message: Message) -> Self:
        sitelink = message.sitelink_asset
        descriptions = [sitelink.description1, sitelink.description2]
        return cls(
            text=sitelink.link_text,
            urls=list(message.final_urls),
            mobile_urls=list(message.final_mobile_urls),
            descriptions=[description for description in descriptions if description],
        )


@dataclass(kw_only=True, order=True)
class Callout:
    text: str

    @classmethod
    def from_message(cls, message: Message) -> Self:
        return cls(text=message.callout_asset.callout_text)


@dataclass(kw_only=True, order=True)
class StructuredSnippet:
    header: str
    values: list[str]

    @classmethod
    def from_message(cls, message: Message) -> Self:
        snippet = message.structured_snippet_asset
        return cls(header=snippet.header, values=list(snippet.values))


@dataclass(kw_only=True, order=True)
class Call:
    country_code: str
    phone_number: str

    @classmethod
    def from_message(cls, message: Message) -> Self:
        call = message.call_asset
        return cls(country_code=call.country_code, phone_number=call.phone_number)


@dataclass(kw_only=True, order=True)
class WhatsAppMessage:
    country_code: str
    phone_number: str
    starter_message: str
    call_to_action: str = ''
    call_to_action_description: str = ''

    def __repr__(self) -> str:
        args = [
            f'country_code={self.country_code!r}',
            f'phone_number={self.phone_number!r}',
            f'starter_message={self.starter_message!r}',
        ]
        if self.call_to_action:
            args.append(f'call_to_action={self.call_to_action!r}')
        if self.call_to_action_description:
            args.append(f'call_to_action_description={self.call_to_action_description!r}')
        return f'WhatsAppMessage({", ".join(args)})'

    @classmethod
    def from_message(cls, message: Message) -> Self:
        business_message = message.business_message_asset
        whatsapp = business_message.whatsapp_info
        action = business_message.call_to_action
        return cls(
            country_code=whatsapp.country_code,
            phone_number=whatsapp.phone_number,
            starter_message=business_message.starter_message,
            call_to_action=_message_field(action, 'call_to_action_selection', ''),
            call_to_action_description=_message_field(action, 'call_to_action_description', ''),
        )


@dataclass(kw_only=True)
class Assets:
    sitelinks: list[Sitelink] = field(default_factory=list)
    callouts: list[Callout] = field(default_factory=list)
    structured_snippets: list[StructuredSnippet] = field(default_factory=list)
    calls: list[Call] = field(default_factory=list)
    whatsapp_messages: list[WhatsAppMessage] = field(default_factory=list)


@dataclass(kw_only=True)
class SearchCampaign(Resource):
    name: str
    budget: Budget
    sitelinks: list[Sitelink]
    callouts: list[Callout]
    structured_snippets: list[StructuredSnippet]
    calls: list[Call]
    whatsapp_messages: list[WhatsAppMessage] = field(default_factory=list)
    ad_groups: list[SearchAdGroup] = field(compare=False)

    def __post_init__(self) -> None:
        self.sitelinks = sorted(self.sitelinks)
        self.callouts = sorted(self.callouts)
        self.structured_snippets = sorted(self.structured_snippets)
        self.calls = sorted(self.calls)
        self.whatsapp_messages = sorted(self.whatsapp_messages)

    def __str__(self) -> str:
        return f'{self.name} {super().__str__()}'

    def children(self) -> list[SearchAdGroup]:
        return self.ad_groups

    @classmethod
    def from_message(
        cls,
        message: Message,
        *,
        assets: Assets,
        ad_groups: list[SearchAdGroup],
        names: dict[str, str] | None = None,
    ) -> Self:
        campaign = message.campaign
        name = cls.normalized_name(campaign.resource_name, name=campaign.name, names=names)
        return cls(
            resource_name=name,
            resource_id=campaign.resource_name,
            name=campaign.name,
            budget=Budget.from_message(message),
            sitelinks=assets.sitelinks,
            callouts=assets.callouts,
            structured_snippets=assets.structured_snippets,
            calls=assets.calls,
            whatsapp_messages=assets.whatsapp_messages,
            ad_groups=ad_groups,
        )
