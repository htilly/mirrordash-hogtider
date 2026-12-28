"""Högtider's logic (julafton, nyår and midsommar), without side effects: the dates, the states and the Swedish words.

Ported from MMM-Julafton's julafton-core.js. There is no network: julafton is 24 December, the advents follow
from the calendar and midsommarafton is the Friday on 19–25 June, so everything here is arithmetic. Every date
is a plain calendar date (datetime.date), so a change to or from summer time can never move a day.
"""

import math
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

WEEKDAYS = ["måndag", "tisdag", "onsdag", "torsdag", "fredag", "lördag", "söndag"]  # date.weekday() order
MONTHS = ["januari", "februari", "mars", "april", "maj", "juni", "juli", "augusti", "september", "oktober",
          "november", "december"]


def days_between(a: date, b: date) -> int:
    """Whole days from a to b (b - a)."""
    return (b - a).days


def is_sunday(day: date) -> bool:
    return day.weekday() == 6


def today_in(timezone: str, now: datetime | None = None) -> date:
    """Today's date in the given IANA time zone (Stockholm when it is unknown)."""
    try:
        zone = ZoneInfo(timezone or "Europe/Stockholm")
    except (KeyError, ValueError):
        zone = ZoneInfo("Europe/Stockholm")
    return (now or datetime.now(zone)).astimezone(zone).date()


def minutes_to_midnight(timezone: str, now: datetime | None = None) -> int:
    """Whole minutes left of today in the given time zone, rounded up: 1440 at midnight, 1 in the last minute."""
    try:
        zone = ZoneInfo(timezone or "Europe/Stockholm")
    except (KeyError, ValueError):
        zone = ZoneInfo("Europe/Stockholm")
    local = (now or datetime.now(zone)).astimezone(zone)
    return 24 * 60 - (local.hour * 60 + local.minute)


# ── Jul ───────────────────────────────────────────────────────────────────────────────────────────────────

def julafton_of(year: int) -> date:
    return date(year, 12, 24)


def advents_of(year: int) -> list[date]:
    """The four advent Sundays. Fourth advent is the last Sunday on or before 24 December, so first advent falls
    on 27 November–3 December, and when 24 December is a Sunday it is both fourth advent and julafton."""
    eve = julafton_of(year)
    fourth = eve - timedelta(days=(eve.weekday() + 1) % 7)
    return [fourth - timedelta(weeks=3), fourth - timedelta(weeks=2), fourth - timedelta(weeks=1), fourth]


def ordinal(n: int) -> str:
    """1 → '1:a', 2 → '2:a', 3 → '3:e', 4 → '4:e'"""
    return f"{n}:a" if n in (1, 2) else f"{n}:e"


# ── Candles ───────────────────────────────────────────────────────────────────────────────────────────────

# A seventh of the wax a week, floored: no candle burns out, and the four always stand as a staircase.
BURN_PER_WEEK = 0.14
MIN_HEIGHT = 0.44


def candle_height(days_lit: int) -> float:
    if days_lit <= 0:
        return 1
    return max(MIN_HEIGHT, 1 - BURN_PER_WEEK * days_lit / 7)


@dataclass(frozen=True)
class Candle:
    index: int  # 1–4
    date: date  # its advent
    lit: bool
    days_lit: int
    height: float  # 0..1 of the full candle


def candle_model(today: date, advents: list[date]) -> list[Candle]:
    """Candle i is lit on advent i and burns from then on. Before first advent all four are dark and full."""
    candles = []
    for i, day in enumerate(advents):
        lit = day <= today
        days_lit = days_between(day, today) if lit else 0
        candles.append(Candle(i + 1, day, lit, days_lit, candle_height(days_lit)))
    return candles


# ── Midsommar ─────────────────────────────────────────────────────────────────────────────────────────────

def midsommarafton_of(year: int) -> date:
    """The Friday that falls on 19–25 June."""
    first = date(year, 6, 19)
    return first + timedelta(days=(4 - first.weekday()) % 7)


# One step a week, counted back from midsommarafton: what has been done to the midsommarstång.
POLE_STEPS = [
    "pole",         # the pole is raised, and that is all there is
    "crossbar",     # the crossbar goes on
    "twine",        # twine wound round them both, to take the leaves
    "lines",        # two lines rigged from the top to the crossbar's ends
    "hoop-left",    # a bare hoop hung from the crossbar
    "hoop-right",   # and its pair
    "thaw",         # the snow is gone from the pole
    "earth",        # and from the ground
    "snowdrops",    # snödroppar at the foot
    "crocus",       # krokus
    "grass",        # the grass turns green
    "anemones",     # vitsippor in it
    "leaves-foot",  # birch leaves wound up the pole from the foot
    "leaves-mid",
    "leaves-top",
    "leaves-bar",   # and out along the crossbar
    "garlands",     # leaves down the two lines
    "ring-left",    # the hoops dressed into rings
    "ring-right",
    "daisies",      # prästkragar on the pole
    "cornflowers",  # blåklint on the crossbar and the rings
    "clover",       # rödklöver on the garlands and the rings
    "crown",        # smörblommor, a posy at the top, a wreath at the crossing
    "ribbons",      # the day itself: blue and yellow ribbons, and a pennant
]


@dataclass(frozen=True)
class Pole:
    week: int
    weeks: int
    dressed: float  # 0 (bare) to 1 (the eve)
    step: int  # how many steps are done
    on: list[str]  # the steps done, in order


def pole_model(days: int, wake_up_days: int) -> Pole:
    """The pole with `days` to go, of a season `wake_up_days` long. A season of 24 weeks or more is one step a
    week, counted back from the eve; a shorter one takes the same steps in bigger strides."""
    weeks = max(1, math.ceil(wake_up_days / 7))
    week = max(0, weeks - math.ceil(max(0, days) / 7))
    dressed = week / weeks
    total = len(POLE_STEPS)
    # JavaScript's Math.round: halves go up
    step = max(0, total - (weeks - week)) if weeks >= total else math.floor(dressed * total + 0.5)
    return Pole(week, weeks, dressed, step, POLE_STEPS[:step])


def midsommar_wake_up(eve: date, asked: int | None) -> int:
    """Days before midsommarafton that the pole goes up: 8 January unless a number of days is asked for."""
    if isinstance(asked, int) and asked >= 0:
        return asked
    return days_between(date(eve.year, 1, 8), eve)


def midsommar_line(today: date, eve: date) -> str:
    days = days_between(today, eve)
    if days == 1:
        return "Midsommarafton är i morgon"
    if days <= 6:
        return "Midsommarafton är på fredag"
    return f"Midsommarafton är fredag {eve.day} {MONTHS[eve.month - 1]}"


# ── The view ──────────────────────────────────────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class Clock:
    """Between jul and nyår: always a little before midnight, five minutes closer a day."""
    days: int
    minutes_to_twelve: int


@dataclass(frozen=True)
class View:
    state: str
    days: int
    target: date
    line: str
    advent_line: str | None
    candles: list[Candle] = field(default_factory=list)
    show_candles: bool = False
    season: str = "jul"
    pole: Pole | None = None
    clock: Clock | None = None


def count_line(days: int, what: str) -> str:
    """'27 dagar till julafton', and '1 dag' when there is one."""
    return f"{days} {'dag' if days == 1 else 'dagar'} till {what}"


def advent_line(today: date, advents: list[date]) -> str:
    """The small line during advent: the next advent and when, or that today is one."""
    if today in advents:
        return f"Idag är det {ordinal(advents.index(today) + 1)} advent"
    upcoming = [i for i, day in enumerate(advents) if day > today]
    if not upcoming:
        return "Alla fyra ljusen brinner"
    nxt = upcoming[0]
    days = days_between(today, advents[nxt])
    when = f"på {WEEKDAYS[advents[nxt].weekday()]}" if days <= 6 else f"om {days} dagar"
    return f"{ordinal(nxt + 1)} advent {when}"


def after_greeting(today: date) -> str:
    return "God jul!" if today.day <= 26 else "God fortsättning!"


def hours_line(minutes: int, year: int) -> str:
    """'5 timmar till 2027' to the nearest hour, and the minutes in the last one."""
    if minutes < 60:
        return f"{minutes} {'minut' if minutes == 1 else 'minuter'} till {year}"
    hours = (minutes + 30) // 60
    return f"{hours} {'timme' if hours == 1 else 'timmar'} till {year}"


def nyar_view(today: date, minutes_left: int | None = None) -> View | None:
    """25 December to 7 January: a countdown to nyårsafton, the eve, and a week of 'Gott nytt år!'."""
    if today.month == 1 and today.day <= 7:
        return View("nyar", 0, today, "Gott nytt år!", None)
    if today.month != 12 or today.day < 25:
        return None
    eve = date(today.year, 12, 31)
    if today == eve:
        line, small = "Idag är det nyårsafton!", "Gott nytt år!"
        if minutes_left is not None:
            line, small = hours_line(minutes_left, today.year + 1), line
        return View("nyarsafton", 0, eve, line, small, clock=Clock(0, 0))
    days = days_between(today, eve)
    return View("after", days, eve, count_line(days, "nyårsafton"), after_greeting(today), clock=Clock(days, days * 5))


def midsommar_view(today: date, wake_up_days: int | None) -> View | None:
    """From 8 January (or wake_up_days out) to midsommardagen; None otherwise."""
    eve = midsommarafton_of(today.year)
    days = days_between(today, eve)
    wake = midsommar_wake_up(eve, wake_up_days)
    if days > wake or days < -1:
        return None
    pole = pole_model(days, wake)
    if days == 0:
        return View("midsommar", 0, eve, "Idag är det midsommarafton!", "Glad midsommar!", season="midsommar", pole=pole)
    if days == -1:
        return View("midsommar", 0, eve, "Glad midsommar!", "Idag är det midsommardagen", season="midsommar", pole=pole)
    return View("midsommar-countdown", days, eve, count_line(days, "midsommar"), midsommar_line(today, eve),
                season="midsommar", pole=pole)


def jul_view(today: date, wake_up_days: int) -> View:
    eve = julafton_of(today.year)
    advents = advents_of(today.year)
    if today == eve:
        line = "Idag är det även 4:e advent" if advents[3] == eve else "God jul!"
        return View("julafton", 0, eve, "Idag är det julafton!", line, candle_model(today, advents), True)
    days = days_between(today, eve)
    if days > wake_up_days:
        return View("quiet", days, eve, count_line(days, "julafton"), None)
    return View("countdown", days, eve, count_line(days, "julafton"), advent_line(today, advents),
                candle_model(today, advents), True)


def compute_view(today: date, *, wake_up_days: int = 60, midsommar: bool = True,
                 midsommar_wake_up_days: int | None = None, minutes_left: int | None = None) -> View:
    """What the row shows today:
    countdown            julafton is ahead and near: candles, the count, the advent line, the star
    julafton             the day itself, no number
    after                25–30 December: the clock counts down to nyårsafton
    nyarsafton           31 December, with fireworks, and the hours to midnight when minutes_left is given
    nyar                 1–7 January: 'Gott nytt år!'
    quiet                the long stretch when jul is far off: one dim line
    midsommar-countdown  from 8 January: the midsommarstång, dressed a little more each week
    midsommar            midsommarafton and midsommardagen"""
    return (nyar_view(today, minutes_left)
            or (midsommar_view(today, midsommar_wake_up_days) if midsommar else None)
            or jul_view(today, wake_up_days))
