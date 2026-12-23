from collections.abc import Sequence
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Literal, Self

from google.protobuf.json_format import MessageToDict
from google.protobuf.message import Message

from stormware.ads.resource import Resource
from stormware.ads.utils import CompactDataclass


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


@dataclass(kw_only=True, repr=False)
class SearchAd(CompactDataclass, Resource):
    headlines: list[Headline]
    descriptions: list[Description]
    urls: list[str]
    mobile_urls: list[str] = field(default_factory=list)

    def __str__(self) -> str:
        return f'{self.headlines[0].text} {super().__str__()}'

    def children(self) -> list[Resource]:
        return []

    @classmethod
    def from_message(
        cls, message: Message, *, resource_id_names: dict[str, str] | None = None,
    ) -> Self:
        ad = message.ad.responsive_search_ad
        headlines = [Headline.from_message(message) for message in ad.headlines]
        name = cls.normalized_name(
            resource_id=message.resource_name,
            name=headlines[0].text,
            resource_id_names=resource_id_names,
        )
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
        resource_id_names: dict[str, str] | None = None,
    ) -> Self:
        name = cls.normalized_name(message.resource_name, message.name, resource_id_names)
        return cls(
            resource_name=name,
            resource_id=message.resource_name,
            name=message.name,
            keywords=keywords,
            ads=ads,
        )


@dataclass(kw_only=True, repr=False)
class Budget(CompactDataclass):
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


@dataclass(kw_only=True, order=True, repr=False)
class Sitelink(CompactDataclass):
    text: str
    urls: list[str]
    mobile_urls: list[str] = field(default_factory=list)
    descriptions: list[str] = field(default_factory=list)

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


@dataclass(kw_only=True, order=True, repr=False)
class WhatsAppMessage(CompactDataclass):
    country_code: str
    phone_number: str
    starter_message: str
    call_to_action: str = ''
    call_to_action_description: str = ''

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


@dataclass(kw_only=True, eq=False)
class Location:  # pylint: disable=eq-without-hash  # Geo IDs can change during resolution.
    location_type: str
    name: str
    canonical_name: str
    country_code: str
    geo_id: str | None = field(default=None, repr=False)

    @property
    def labels(self) -> tuple[str, str, str, str]:
        return self.location_type, self.name, self.canonical_name, self.country_code

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Location):
            return NotImplemented
        if self.geo_id is not None:
            return self.geo_id == other.geo_id
        return other.geo_id is None and self.labels == other.labels

    def __lt__(self, other: object) -> bool:
        if not isinstance(other, Location):
            return NotImplemented
        return self.labels < other.labels

    @classmethod
    def from_message(cls, message: Message) -> Self:
        return cls(
            location_type=message.target_type,
            name=message.name,
            canonical_name=message.canonical_name,
            country_code=message.country_code,
            geo_id=message.resource_name,
        )


@dataclass(kw_only=True, order=True, repr=False)
class RadiusTarget(CompactDataclass):
    latitude: Decimal
    longitude: Decimal
    radius: Decimal
    unit: Literal['km', 'mi']

    def __init__(
        self,
        *,
        latitude: str | Decimal,
        longitude: str | Decimal,
        radius: str | Decimal,
        unit: Literal['km', 'mi'],
    ) -> None:
        self.latitude = Decimal(latitude)
        self.longitude = Decimal(longitude)
        self.radius = Decimal(radius)
        self.unit = unit

    @classmethod
    def from_message(cls, message: Message) -> Self:
        point = message.geo_point
        unit: Literal['km', 'mi']
        units = _message_field(message, 'radius_units')
        match units:
            case 'KILOMETERS':
                unit = 'km'
            case 'MILES':
                unit = 'mi'
            case _:
                raise ValueError(f'Unsupported proximity radius unit: {units!r}')
        return cls(
            latitude=Decimal(point.latitude_in_micro_degrees).scaleb(-6),
            longitude=Decimal(point.longitude_in_micro_degrees).scaleb(-6),
            radius=str(message.radius),
            unit=unit,
        )


@dataclass(kw_only=True, repr=False)
class Targeting(CompactDataclass):
    include_locations: list[Location] = field(default_factory=list)
    exclude_locations: list[Location] = field(default_factory=list)
    include_radii: list[RadiusTarget] = field(default_factory=list)
    exclude_demographics: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.include_locations = sorted(self.include_locations)
        self.exclude_locations = sorted(self.exclude_locations)
        self.include_radii = sorted(self.include_radii)
        self.exclude_demographics = sorted(set(self.exclude_demographics))

    @classmethod
    def from_messages(
        cls,
        messages: Sequence[Message],
        *,
        geo_id_locations: dict[str, Location],
    ) -> Self:
        include_locations: list[Location] = []
        exclude_locations: list[Location] = []
        include_radii: list[RadiusTarget] = []
        exclude_demographics: list[str] = []
        for message in messages:
            if message.HasField('location'):
                location = geo_id_locations[message.location.geo_target_constant]
                locations = exclude_locations if message.negative else include_locations
                locations.append(location)
            elif message.HasField('proximity'):
                include_radii.append(RadiusTarget.from_message(message.proximity))
            elif message.negative:
                criterion = MessageToDict(message, preserving_proto_field_name=True)
                criterion_type = criterion.get('type_')
                if criterion_type in {'AGE_RANGE', 'GENDER', 'INCOME_RANGE'}:
                    dimension = criterion_type.lower()
                    exclusion = f'{dimension}:{criterion[dimension]["type_"]}'
                    exclude_demographics.append(exclusion)

        return cls(
            include_locations=include_locations,
            exclude_locations=exclude_locations,
            include_radii=include_radii,
            exclude_demographics=exclude_demographics,
        )


@dataclass(kw_only=True, repr=False)
class SearchCampaign(CompactDataclass, Resource):  # pylint: disable=too-many-instance-attributes
    name: str
    budget: Budget
    targeting: Targeting | None = None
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
        targeting: Targeting | None = None,
        resource_id_names: dict[str, str] | None = None,
    ) -> Self:
        campaign = message.campaign
        name = cls.normalized_name(
            resource_id=campaign.resource_name,
            name=campaign.name,
            resource_id_names=resource_id_names,
        )
        return cls(
            resource_name=name,
            resource_id=campaign.resource_name,
            name=campaign.name,
            budget=Budget.from_message(message),
            targeting=targeting,
            sitelinks=assets.sitelinks,
            callouts=assets.callouts,
            structured_snippets=assets.structured_snippets,
            calls=assets.calls,
            whatsapp_messages=assets.whatsapp_messages,
            ad_groups=ad_groups,
        )
