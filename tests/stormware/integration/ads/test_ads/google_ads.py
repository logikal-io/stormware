from stormware.google.ads.resources import (
    Budget, Call, Callout, Description, Headline, Location, RadiusTarget, SearchAd,
    SearchAdGroup, SearchCampaign, Sitelink, StructuredSnippet, Targeting, WhatsAppMessage,
)

COUNTRY_SWITZERLAND = Location(
    location_type='Country',
    name='Switzerland',
    canonical_name='Switzerland',
    country_code='CH',
)

COUNTRY_UNITED_KINGDOM = Location(
    location_type='Country',
    name='United Kingdom',
    canonical_name='United Kingdom',
    country_code='GB',
)

RADIUS_BERLIN_1_KM = RadiusTarget(
    latitude='52.520007',
    longitude='13.404954',
    radius='1.0',
    unit='km',
)

RADIUS_NEW_YORK_1_MI = RadiusTarget(
    latitude='40.712775',
    longitude='-74.005973',
    radius='1.0',
    unit='mi',
)

EXISTING_AD = SearchAd(
    resource_name='mindlab',
    headlines=[
        Headline('MindLab', pinned_to=1),
        Headline('Data science toolbox', pinned_to=2),
        Headline('Open source', pinned_to=3),
    ],
    descriptions=[
        Description(
            'Python data science toolbox for high quality, efficient data science work.',
            pinned_to=1,
        ),
        Description('Open source and completely free.', pinned_to=2),
    ],
    urls=['https://docs.logikal.io/mindlab/latest/'],
)

EXISTING_AD_GROUP = SearchAdGroup(
    resource_name='mindlab',
    name='MindLab',
    keywords=[
        '"matplotlib"',
        '"python data science"',
        '[new test keyword]',  # added line to trigger changes
    ],
    ads=[EXISTING_AD],
)

EXISTING_CAMPAIGN = SearchCampaign(
    resource_name='mindlab',
    name='MindLab',
    budget=Budget(amount='10.00', currency_code='CHF', period='daily'),
    targeting=Targeting(
        include_locations=[COUNTRY_SWITZERLAND, COUNTRY_UNITED_KINGDOM],
        include_radii=[RADIUS_BERLIN_1_KM, RADIUS_NEW_YORK_1_MI],
        exclude_demographics=['age_range:AGE_RANGE_18_24', 'age_range:AGE_RANGE_65_UP'],
    ),
    sitelinks=[
        Sitelink(text='Magics', urls=['https://docs.logikal.io/mindlab/latest/magics.html']),
        Sitelink(
            text='Plotting',
            urls=['https://docs.logikal.io/mindlab/latest/plotting.html'],
            descriptions=['Create professional plots easily.', 'Sensible plots.'],
        ),
    ],
    callouts=[
        Callout(text='Data science toolbox'),
        Callout(text='Free and open source'),
    ],
    structured_snippets=[
        StructuredSnippet(
            header='Service catalog',
            values=['Data science toolbox', 'Plotting', 'Magics'],
        ),
    ],
    calls=[Call(country_code='CH', phone_number='078 123 4567')],
    whatsapp_messages=[
        WhatsAppMessage(
            country_code='CH',
            phone_number='078 123 4567',
            starter_message='Hello!',
            call_to_action='LEARN_MORE',
            call_to_action_description='Call us to learn more.',
        ),
    ],
    ad_groups=[EXISTING_AD_GROUP],
)

NEW_AD = SearchAd(
    resource_name='new_ad',
    headlines=[Headline('New ad')],
    descriptions=[Description('New ad description')],
    urls=['https://logikal.io'],
)

NEW_AD_GROUP = SearchAdGroup(
    resource_name='new_ad_group',
    name='New ad group',
    keywords=['new keyword'],
    ads=[NEW_AD],
)

NEW_CAMPAIGN = SearchCampaign(
    resource_name='new_campaign',
    name='New campaign',
    budget=Budget(amount='10.00', currency_code='CHF', period='daily'),
    sitelinks=[],
    callouts=[],
    structured_snippets=[],
    calls=[],
    ad_groups=[NEW_AD_GROUP],
)

ADS = [EXISTING_CAMPAIGN, NEW_CAMPAIGN]
