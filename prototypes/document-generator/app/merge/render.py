"""Builds the merge context for one recipient's letter.

This is the single source of truth for the document content — the Jinja
template (templates/letter.html) only lays it out, it makes no wording
decisions. English and French are two hand-written paragraph builders, not
one template with swapped strings, because the two source letters are not
symmetric translations of each other: which phrases are bold, and which
dates carry the year, differs by language. That's faithful to the real
letters, not an oversight — see the README for what a second (real, not
demo) language would need instead.
"""
from __future__ import annotations

from typing import Any

from .dates import format_date


def _bold(text: str) -> dict:
    return {"text": text, "bold": True}


def _plain(text: str) -> dict:
    return {"text": text, "bold": False}


def _runs(*parts: Any) -> list[dict]:
    """parts are either plain strings or dicts already built by _bold()."""
    return [_plain(p) if isinstance(p, str) else p for p in parts]


def body_en(event: dict) -> list[list[dict]]:
    week_start = format_date(event["start"], "en", no_year=True)
    week_end = format_date(event["closing"], "en")
    climax = format_date(event["closing"], "en")
    return [
        _runs(
            "With joy and gratitude, we write to share an invitation from ",
            _bold(event["church"]),
            "."
        ),
        _runs(
            "We are delighted to invite you to join us for a week of spiritual celebration to be held from ",
            _bold(f"{week_start} to {week_end},"),
            " under the theme:",
        ),
        _runs("“", _bold(event["theme_en"]), f"” ({event['ref_display']})"),
        _runs(
            "Throughout this week, different preachers will proclaim the Word of God, "
            "strengthening our faith and leading us in worship, praise, testimonies, and fellowship."
        ),
        _runs(
            _bold(f"On {climax}, at {event['climax_time']}"),
            f", we will have the honor of welcoming Pastor "
            f"{event['preacher']} as our guest preacher.",
        ),
        _runs(
            "We would be honored by your presence, as well as that of your members and friends, "
            "so that together we may lift our voices in worship, praise, and thanksgiving."
        ),
        _runs(
            "Awaiting the joy of sharing these moments with you, we extend our "
            "warmest Christian greetings and pray that the Lord will continue to bless and keep you in "
            "His service."
        ),
    ]


def body_fr(event: dict) -> list[list[dict]]:
    week_start = format_date(event["start"], "fr", day_only=True)
    night_end = format_date(event["nightend"], "fr")
    climax = format_date(event["closing"], "fr")
    return [
        _runs(
            "Avec joie et gratitude, nous vous écrivons au nom de ",
            _bold(event["church_fr"]),
            " pour partager une invitation.",
        ),
        _runs(
            "Nous avons l’honneur de vous inviter à une "
            "semaine de célébration spirituelle qui se déroulera ",
            _bold(f"du {week_start} au {night_end}"),
            f", tous les soirs de {event['night_hours']}, sous le thème :",
        ),
        _runs(_bold(f"« {event['theme_fr']} » ({event['ref_display']})")),
        _runs(
            "Pendant cette semaine, plusieurs prédicateurs viendront "
            "proclamer la Parole de Dieu pour nourrir notre foi. Louanges, "
            "adoration, témoignages et communion fraternelle seront au rendez-vous."
        ),
        _runs(
            f"Le {climax}, à {event['climax_time']}, nous aurons "
            "la joie d’accueillir comme prédicateur principal le ",
            _bold(f"Pasteur {event['preacher']},"),
            " qui apportera le message de cette célébration.",
        ),
        _runs(
            "Nous serions honorés de votre présence, ainsi que celle de vos membres et amis, "
            "afin que nous puissions ensemble adorer et rendre grâce."
        ),
        _runs(
            "Dans l’attente de partager ces moments avec vous, nous vous "
            "adressons nos salutations fraternelles, et prions que le Seigneur bénisse votre ministère."
        ),
    ]


def body_en_moisson(event: dict) -> list[list[dict]]:
    """Harvest (Moisson) service welcome/invitation — a distinct occasion
    from the revival-week invitation above: one Sunday, a stewardship
    theme, no nightly services. Structurally modeled on a real FSBFMC
    Moisson bulletin's welcome address (greeting, thanksgiving, guest
    preacher, closing blessing) but written occasion-neutral — no names,
    dates, or attendee details carried over from that source.
    """
    day = format_date(event["closing"], "en")
    return [
        _runs(
            "With grateful hearts, we write on behalf of ",
            _bold(event["church"]),
            "."
        ),
        _runs(
            "We are pleased to invite you to join us for our Harvest (Moisson) Service, "
            "to be held on ",
            _bold(day),
            ", under the theme:",
        ),
        _runs("“", _bold(event["theme_en"]), f"” ({event['ref_display']})"),
        _runs(
            "This is a time of thanksgiving, when we come together as a church family "
            "to celebrate God's provision over the past year and bring our offerings before Him."
        ),
        _runs(
            _bold(f"Our guest preacher for this service will be Pastor {event['preacher']}"),
            ", and we look forward to a time of worship, fellowship, and the Word of God.",
        ),
        _runs(
            "We would be honored by your presence, as well as that of your members and friends, "
            "as together we give thanks for God's faithfulness."
        ),
        _runs(
            "Awaiting the joy of celebrating this harvest season with you, we extend our "
            "warmest Christian greetings."
        ),
    ]


def body_fr_moisson(event: dict) -> list[list[dict]]:
    day = format_date(event["closing"], "fr")
    return [
        _runs(
            "C'est avec un cœur reconnaissant que nous vous écrivons au nom de ",
            _bold(event["church_fr"]),
            ".",
        ),
        _runs(
            "Nous avons le plaisir de vous inviter à notre Fête de la Moisson, qui aura lieu le ",
            _bold(day),
            ", sous le thème :",
        ),
        _runs(_bold(f"« {event['theme_fr']} » ({event['ref_display']})")),
        _runs(
            "C'est un temps d'action de grâce, où nous nous rassemblons en famille d'église "
            "pour célébrer la provision de Dieu au cours de l'année écoulée et présenter nos "
            "offrandes devant Lui."
        ),
        _runs(
            _bold(f"Notre prédicateur invité pour ce service sera le Pasteur {event['preacher']}"),
            ", et nous attendons avec joie un temps d'adoration, de communion fraternelle "
            "et de la Parole de Dieu.",
        ),
        _runs(
            "Nous serions honorés de votre présence, ainsi que celle de vos membres et amis, "
            "afin que nous puissions ensemble rendre grâce pour la fidélité de Dieu."
        ),
        _runs(
            "Dans l'attente de célébrer cette saison de moisson avec vous, nous vous adressons "
            "nos salutations chrétiennes les plus chaleureuses."
        ),
    ]


OCCASIONS = {
    "invitation": {"label": "Anniversary / revival week", "body_en": body_en, "body_fr": body_fr},
    "moisson": {"label": "Harvest (Moisson) service", "body_en": body_en_moisson, "body_fr": body_fr_moisson},
}


def roster_groups(roster: dict) -> list[dict]:
    def lines(key: str) -> list[str]:
        return [line.strip() for line in roster.get(key, "").splitlines() if line.strip()]

    # Note: the group's people list is keyed "names", not "items" — a dict
    # literally has a built-in method called .items(), and Jinja's `grp.items`
    # attribute lookup would silently resolve to that bound method instead
    # of a same-named dict key, breaking the {% for %} loop in the template.
    return [
        {"css": "pastors", "title": "PASTORS", "names": lines("pastors")},
        {"css": "exec", "title": "EXECUTIVE BOARD", "names": lines("board")},
        {"css": "counsel", "title": "COUNSELORS", "names": lines("counselors")},
        {"css": "deacons", "title": "DEACONS:", "names": lines("deacons")},
    ]


def build_letter_context(state: dict, recipient: dict) -> dict:
    """Merge church + roster + event + one recipient into a template context."""
    church = state["church"]
    event = dict(state["event"])
    event["church"] = church["name"]
    event["church_fr"] = church["name_fr"]
    event["ref_display"] = event["ref"].replace("-", "‑")

    occasion = OCCASIONS.get(event.get("occasion", "invitation"), OCCASIONS["invitation"])
    is_fr = recipient["lang"] == "fr"
    paragraphs = occasion["body_fr"](event) if is_fr else occasion["body_en"](event)

    return {
        "church": church,
        "roster_groups": roster_groups(state["roster"]),
        "event": event,
        "recipient": recipient,
        "subject_label": "Objet" if is_fr else "Subject",
        "closing_label": "Pour le comité d’organisation," if is_fr else "For the Organizing Committee,",
        "paragraphs": paragraphs,
    }


def build_envelope_context(state: dict, recipient: dict) -> dict:
    """Same church + recipient data as the letter, laid out for a #10 envelope.

    Deliberately doesn't touch `event` — an envelope doesn't carry event
    details, just who it's from and who it's to.
    """
    return {
        "church": state["church"],
        "recipient": recipient,
    }
