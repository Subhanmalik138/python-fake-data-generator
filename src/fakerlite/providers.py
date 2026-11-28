"""Built-in value providers.

Every provider is a plain function ``(rng, spec, ctx) -> value`` where
``rng`` is a ``random.Random`` instance owned by the generator (so output
is fully determined by the seed), ``spec`` is the field's schema dict and
``ctx`` is the record built so far, which lets ``template`` and ``ref``
fields reuse values generated earlier in the same record.
"""

from __future__ import annotations

import ipaddress
import random
import re
import string
import uuid
from datetime import date, datetime, timedelta

# ---------------------------------------------------------------------------
# Word pools. Deliberately small, curated lists: they only have to look
# plausible, and keeping them in-code is what makes the tool zero-dependency.
# ---------------------------------------------------------------------------

FIRST_NAMES = [
    "Aisha", "Liam", "Sofia", "Noah", "Maya", "Ethan", "Zara", "Lucas",
    "Amara", "Owen", "Nina", "Felix", "Priya", "Hugo", "Layla", "Marco",
    "Ines", "Kai", "Rosa", "Dmitri", "Hana", "Omar", "Elif", "Jonas",
    "Tara", "Mateo", "Anya", "Yusuf", "Clara", "Ravi", "Elena", "Sam",
    "Nadia", "Tomas", "Ivy", "Kofi", "Lena", "Arjun", "Mila", "Diego",
]

LAST_NAMES = [
    "Khan", "Smith", "Garcia", "Novak", "Ali", "Muller", "Rossi",
    "Kim", "Patel", "Silva", "Haddad", "Berg", "Costa", "Okafor",
    "Larsen", "Dubois", "Ahmed", "Kowalski", "Tanaka", "Meyer",
    "Ivanov", "Fernandez", "Nakamura", "Osei", "Petrov", "Singh",
    "Weber", "Moreau", "Yilmaz", "Costa", "Rahman", "Fischer",
]

CITIES = [
    "Lahore", "Berlin", "Tokyo", "Toronto", "Lagos", "Oslo", "Mumbai",
    "Lisbon", "Seoul", "Cairo", "Sydney", "Warsaw", "Nairobi", "Lima",
    "Vienna", "Jakarta", "Dublin", "Bangkok", "Montreal", "Athens",
]

COUNTRIES = [
    "Pakistan", "Germany", "Japan", "Canada", "Nigeria", "Norway",
    "India", "Portugal", "South Korea", "Egypt", "Australia", "Poland",
    "Kenya", "Peru", "Austria", "Indonesia", "Ireland", "Thailand",
    "Brazil", "Greece",
]

COMPANIES = [
    "Northwind Labs", "Bluepeak Analytics", "Cedar & Co", "Vertex Systems",
    "Harborlight", "Quantum Quill", "Atlas Freight", "Lumen Works",
    "Foxglove Media", "Ironwood Robotics", "Silverline Health",
    "Pinnacle Foods", "Driftwood Studio", "Meridian Pay", "Solstice Energy",
]

STREETS = [
    "Maple Avenue", "Station Road", "Cedar Lane", "Market Street",
    "Hillcrest Drive", "Riverside Walk", "Elm Court", "Victoria Road",
    "Jasmine Street", "Oakwood Boulevard", "Harbor View", "Palm Grove",
]

WORDS = [
    "amber", "bridge", "cinder", "delta", "ember", "falcon", "granite",
    "harbor", "ivory", "juniper", "kepler", "lantern", "meadow", "north",
    "onyx", "prairie", "quartz", "raven", "summit", "tundra", "umbra",
    "velvet", "willow", "yonder", "zephyr", "cobalt", "marble", "orchard",
    "saffron", "timber", "voyage", "walnut",
]

EMAIL_DOMAINS = ["example.com", "mail.io", "testmail.org", "demo.net"]

_TEMPLATE_REF = re.compile(r"\{([A-Za-z_][A-Za-z0-9_]*)\}")


def _choice(rng: random.Random, pool):
    return pool[rng.randrange(len(pool))]


def _int(rng, spec, ctx):
    return rng.randint(int(spec.get("min", 0)), int(spec.get("max", 100)))


def _float(rng, spec, ctx):
    value = rng.uniform(float(spec.get("min", 0.0)), float(spec.get("max", 1.0)))
    if "round" in spec:
        value = round(value, int(spec["round"]))
    return value


def _bool(rng, spec, ctx):
    return rng.random() < float(spec.get("p", 0.5))


def _uuid(rng, spec, ctx):
    # random.Random has no uuid helper; derive one from its own stream so
    # the value still depends only on the seed.
    return str(uuid.UUID(int=rng.getrandbits(128), version=4))


def _hex(rng, spec, ctx):
    length = int(spec.get("length", 8))
    return "".join(rng.choice(string.hexdigits.lower()) for _ in range(length))


def _word(rng, spec, ctx):
    return _choice(rng, WORDS)


def _sentence(rng, spec, ctx):
    n = rng.randint(int(spec.get("min_words", 4)), int(spec.get("max_words", 10)))
    words = [_choice(rng, WORDS) for _ in range(n)]
    words[0] = words[0].capitalize()
    return " ".join(words) + "."


def _paragraph(rng, spec, ctx):
    n = rng.randint(int(spec.get("min_sentences", 2)), int(spec.get("max_sentences", 4)))
    sentences = []
    for _ in range(n):
        words = [_choice(rng, WORDS) for _ in range(rng.randint(4, 10))]
        words[0] = words[0].capitalize()
        sentences.append(" ".join(words) + ".")
    return " ".join(sentences)


def _first_name(rng, spec, ctx):
    return _choice(rng, FIRST_NAMES)


def _last_name(rng, spec, ctx):
    return _choice(rng, LAST_NAMES)


def _name(rng, spec, ctx):
    return f"{_choice(rng, FIRST_NAMES)} {_choice(rng, LAST_NAMES)}"


def _username(rng, spec, ctx):
    base = f"{_choice(rng, FIRST_NAMES)}.{_choice(rng, LAST_NAMES)}".lower()
    if rng.random() < 0.5:
        base += str(rng.randint(1, 99))
    return base


def _email(rng, spec, ctx):
    local = f"{_choice(rng, FIRST_NAMES)}.{_choice(rng, LAST_NAMES)}".lower()
    domain = spec.get("domain") or _choice(rng, EMAIL_DOMAINS)
    return f"{local}@{domain}"


def _phone(rng, spec, ctx):
    return f"+{rng.randint(1, 99)}-{rng.randint(100, 999)}-{rng.randint(100, 999)}-{rng.randint(1000, 9999)}"


def _ipv4(rng, spec, ctx):
    return str(ipaddress.IPv4Address(rng.getrandbits(32)))


def _ipv6(rng, spec, ctx):
    return str(ipaddress.IPv6Address(rng.getrandbits(128)))


def _url(rng, spec, ctx):
    slug = "-".join(_choice(rng, WORDS) for _ in range(rng.randint(1, 3)))
    return f"https://www.{slug}.{_choice(rng, ['com', 'io', 'org', 'net'])}"


def _date(rng, spec, ctx):
    start = _parse_date(spec.get("start", "2000-01-01"))
    end = _parse_date(spec.get("end", "2030-12-31"))
    delta = (end - start).days
    return (start + timedelta(days=rng.randint(0, delta))).isoformat()


def _datetime(rng, spec, ctx):
    start = _parse_datetime(spec.get("start", "2000-01-01T00:00:00"))
    end = _parse_datetime(spec.get("end", "2030-12-31T23:59:59"))
    seconds = int((end - start).total_seconds())
    return (start + timedelta(seconds=rng.randint(0, seconds))).isoformat()


def _timestamp(rng, spec, ctx):
    start = _parse_datetime(spec.get("start", "2020-01-01T00:00:00"))
    end = _parse_datetime(spec.get("end", "2030-12-31T23:59:59"))
    seconds = int((end - start).total_seconds())
    return int((start + timedelta(seconds=rng.randint(0, seconds))).timestamp())


def _city(rng, spec, ctx):
    return _choice(rng, CITIES)


def _country(rng, spec, ctx):
    return _choice(rng, COUNTRIES)


def _company(rng, spec, ctx):
    return _choice(rng, COMPANIES)


def _address(rng, spec, ctx):
    return f"{rng.randint(1, 999)} {_choice(rng, STREETS)}, {_choice(rng, CITIES)}"


def _pick(rng, spec, ctx):
    return _choice(rng, list(spec["values"]))


def _const(rng, spec, ctx):
    return spec["value"]


def _ref(rng, spec, ctx):
    return ctx[spec["field"]]


def _template(rng, spec, ctx):
    def repl(match):
        return str(ctx[match.group(1)])

    return _TEMPLATE_REF.sub(repl, spec["template"])


def _parse_date(value):
    if isinstance(value, date):
        return value
    return date.fromisoformat(str(value))


def _parse_datetime(value):
    if isinstance(value, datetime):
        return value
    return datetime.fromisoformat(str(value))


#: name -> provider function. ``object`` and ``list`` live in generator.py
#: because they recurse into the schema; everything else is a leaf.
PROVIDERS = {
    "int": _int,
    "float": _float,
    "bool": _bool,
    "uuid": _uuid,
    "hex": _hex,
    "word": _word,
    "sentence": _sentence,
    "paragraph": _paragraph,
    "name": _name,
    "first_name": _first_name,
    "last_name": _last_name,
    "username": _username,
    "email": _email,
    "phone": _phone,
    "ipv4": _ipv4,
    "ipv6": _ipv6,
    "url": _url,
    "date": _date,
    "datetime": _datetime,
    "timestamp": _timestamp,
    "city": _city,
    "country": _country,
    "company": _company,
    "address": _address,
    "pick": _pick,
    "const": _const,
    "ref": _ref,
    "template": _template,
}

#: One-line help shown by ``fakerlite types``.
DESCRIPTIONS = {
    "int": "integer in [min, max] (default 0..100)",
    "float": "float in [min, max] (default 0..1), optional 'round'",
    "bool": "true/false, 'p' is the probability of true (default 0.5)",
    "uuid": "random UUID v4",
    "hex": "hex string, 'length' chars (default 8)",
    "word": "a word from the built-in pool",
    "sentence": "a sentence of min_words..max_words words (default 4..10)",
    "paragraph": "min_sentences..max_sentences sentences (default 2..4)",
    "name": "full name",
    "first_name": "a first name",
    "last_name": "a last name",
    "username": "lowercase first.last, sometimes with a number",
    "email": "name@domain, optional fixed 'domain'",
    "phone": "international-style phone number",
    "ipv4": "random IPv4 address",
    "ipv6": "random IPv6 address",
    "url": "https URL with a word slug",
    "date": "ISO date between 'start' and 'end' (default 2000..2030)",
    "datetime": "ISO datetime between 'start' and 'end'",
    "timestamp": "Unix timestamp between 'start' and 'end'",
    "city": "a city name",
    "country": "a country name",
    "company": "a company name",
    "address": "street address with city",
    "pick": "one of 'values' (a list)",
    "const": "always the literal 'value'",
    "ref": "copy of another field in the same record ('field')",
    "template": "string with {field} placeholders filled from the record",
    "object": "nested record; 'fields' holds the sub-schema",
    "list": "array of 'item' values, length min..max (default 1..3)",
}
