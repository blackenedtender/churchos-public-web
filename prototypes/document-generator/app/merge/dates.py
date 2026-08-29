"""Locale-formatted dates for the letter merge, without relying on OS locale data.

Windows and macOS ship different, inconsistently-named locales for
``locale.setlocale(locale.LC_TIME, "fr_FR")``, so this uses small fixed
lookup tables instead. That keeps rendering identical across machines.
"""
from __future__ import annotations

import datetime

EN_WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
EN_MONTHS = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
]
FR_WEEKDAYS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
FR_MONTHS = [
    "janvier", "février", "mars", "avril", "mai", "juin",
    "juillet", "août", "septembre", "octobre", "novembre", "décembre",
]


def ordinal(n: int) -> str:
    if 10 <= n % 100 <= 20:
        suffix = "th"
    else:
        suffix = {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{suffix}"


def format_date(iso_date: str, lang: str, *, no_year: bool = False, day_only: bool = False) -> str:
    """Match the source letters' phrasing exactly.

    English: "Sunday, November 30th, 2025" (or without the year: "Sunday, November 23rd").
    French: "dimanche 30 novembre 2025" (or day-only: "dimanche 23").

    A blank date is a real, expected state for a fresh staff-entry draft —
    return a plain placeholder instead of crashing the whole letter.
    """
    if not iso_date:
        return "(date not set)" if lang == "en" else "(date non définie)"
    d = datetime.date.fromisoformat(iso_date)
    if lang == "en":
        weekday = EN_WEEKDAYS[d.weekday()]
        month = EN_MONTHS[d.month - 1]
        day = ordinal(d.day)
        if no_year:
            return f"{weekday}, {month} {day}"
        return f"{weekday}, {month} {day}, {d.year}"

    weekday = FR_WEEKDAYS[d.weekday()]
    month = FR_MONTHS[d.month - 1]
    if day_only:
        return f"{weekday} {d.day}"
    return f"{weekday} {d.day} {month} {d.year}"
