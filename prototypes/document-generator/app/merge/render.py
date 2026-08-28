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
            "Fifteen years have flowed like a river of grace. Fifteen years in which the Lord has "
            "guided our steps, wiped away our tears, and filled our hearts with joy. Today, we pause "
            "to say: Thus far the Lord has helped us!"
        ),
        _runs(
            "It is with great joy and profound gratitude that we announce the celebration of the 15th "
            f"anniversary of {event['church']}. Fifteen years of worship, service, and testimony to the "
            "unfailing faithfulness of our God."
        ),
        _runs(
            "We are delighted to invite you to join us for a week of spiritual celebration to be held from ",
            _bold(f"{week_start} to {week_end},"),
            " under the theme:",
        ),
        _runs("“", _bold(event["theme_en"]), f"” ({event['ref_display']})"),
        _runs(
            "Throughout this blessed week, different preachers will proclaim the Word of God, "
            "strengthening our faith and leading us in joyful worship, praise, testimonies, and fellowship."
        ),
        _runs(
            _bold(f"On {climax}, at {event['climax_time']}"),
            f", the highlight of this celebration, we will have the great honor of welcoming Pastor "
            f"{event['preacher']} as our guest preacher to deliver the anniversary message.",
        ),
        _runs(
            "We would be deeply honored by your presence, as well as that of your members and friends, "
            "so that together we may lift our voices in worship, psalmody, and adoration to the One who "
            "has brought us this far and who leads us with hope into the future."
        ),
        _runs(
            "Awaiting the joy of sharing these moments of grace and thanksgiving with you, we extend our "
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
            "Avec une immense joie et une profonde gratitude, nous venons partager avec vous une "
            "nouvelle qui réjouit nos cœurs : ",
            _bold(event["church_fr"]),
            " fête ses quinze ans d'existence. Quinze années de grâce, de fidélité "
            "divine, de combats et de victoires, mais surtout de bénédictions qui témoignent "
            "de la main puissante de notre Dieu.",
        ),
        _runs(
            "À cette occasion, nous avons l'honneur et le privilège de vous inviter à une "
            "grande semaine de célébration spirituelle qui se déroulera ",
            _bold(f"du {week_start} au {night_end}"),
            f", tous les soirs de {event['night_hours']}, sous le thème :",
        ),
        _runs(_bold(f"« {event['theme_fr']} » ({event['ref_display']})")),
        _runs(
            "Pendant toute cette semaine de réjouissance, plusieurs prédicateurs viendront "
            "proclamer la Parole de Dieu pour édifier son peuple et nourrir notre foi. Louanges, "
            "adoration, témoignages et communion fraternelle seront au rendez-vous, pour la gloire "
            "du Seigneur."
        ),
        _runs(
            f"Le {climax}, à {event['climax_time']}, jour solennel de l'anniversaire, nous aurons "
            "l'immense joie d'accueillir comme prédicateur principal le ",
            _bold(f"Pasteur {event['preacher']},"),
            " qui apportera le message central de cette célébration.",
        ),
        _runs(
            "Chers frères et sœurs, nous serions profondément honorés de votre "
            "présence, ainsi que celle de vos membres et amis, afin que nous puissions ensemble "
            "élever nos voix, psalmodier, louer et adorer Celui qui nous a conduits jusqu'ici et "
            "qui nous projette vers l'avenir avec espérance."
        ),
        _runs(
            "Dans l'attente de vivre avec vous ces moments empreints de grâce et de joie, nous vous "
            "adressons nos salutations les plus fraternelles, et nous prions que le Seigneur continue de "
            "vous bénir et de vous garder dans son service."
        ),
    ]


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

    is_fr = recipient["lang"] == "fr"
    paragraphs = body_fr(event) if is_fr else body_en(event)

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
