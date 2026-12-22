from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Literal, Self

from google.protobuf.json_format import MessageToDict
from google.protobuf.message import Message

from stormware.ads.resource import Resource


def _message_field(message: Message, field_name: str) -> Any:
    return MessageToDict(message, preserving_proto_field_name=True).get(field_name)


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
    final_urls: list[str]
    final_mobile_urls: list[str]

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
            final_urls=list(message.ad.final_urls),
            final_mobile_urls=list(message.ad.final_mobile_urls),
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


@dataclass(kw_only=True)
class SearchCampaign(Resource):
    name: str
    budget: Budget
    ad_groups: list[SearchAdGroup] = field(compare=False)

    def __str__(self) -> str:
        return f'{self.name} {super().__str__()}'

    def children(self) -> list[SearchAdGroup]:
        return self.ad_groups

    @classmethod
    def from_message(
        cls,
        message: Message,
        *,
        ad_groups: list[SearchAdGroup],
        names: dict[str, str] | None = None,
    ) -> Self:
        campaign = message.campaign
        name = cls.normalized_name(campaign.resource_name, name=campaign.name, names=names)
        return cls(
            resource_name=name,
            resource_id=campaign.resource_name,
            name=campaign.name,
            ad_groups=ad_groups,
            budget=Budget.from_message(message),
        )
