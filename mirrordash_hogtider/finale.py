"""The new-year finale: the last two minutes in seconds, as large as the screen allows, then rockets.

Only an instance placed in the Foreground shows it. It is pure CSS, so the module needs no permission to run
scripts: the card is drawn once and its animation delays carry the clock from there.
"""

import math
import random
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

COUNTDOWN = 120  # seconds before midnight that the finale starts
TEST_COUNTDOWN, TEST_AFTER = 15, 30  # a rehearsal: seconds counted, seconds of rockets
COLOURS = ["#ffd27f", "#ff7b7b", "#8fc0ff", "#a5ec9a", "#fff3d4", "#d9a2ff"]


def zone_of(timezone: str) -> ZoneInfo:
    try:
        return ZoneInfo(timezone or "Europe/Stockholm")
    except (KeyError, ValueError):
        return ZoneInfo("Europe/Stockholm")


def new_year_near(now: datetime) -> datetime:
    """The midnight this finale belongs to: the coming one in December, else the one just passed."""
    year = now.year + 1 if now.month == 12 else now.year
    return datetime(year, 1, 1, tzinfo=now.tzinfo)


def window(now: datetime, after_minutes: int) -> tuple[datetime, datetime, datetime]:
    """(start, midnight, end) of the finale."""
    midnight = new_year_near(now)
    return (midnight - timedelta(seconds=COUNTDOWN), midnight, midnight + timedelta(minutes=after_minutes))


def seconds(now: datetime, midnight: datetime, countdown: int) -> list[dict]:
    """Each number still to be shown and its animation delay: n shows while n-1 < seconds left <= n."""
    left = (midnight - now).total_seconds()
    return [{"n": n, "delay": f"{left - n:.2f}"} for n in range(min(countdown, math.ceil(left)), 0, -1)]


def bursts(count: int = 22, seed: int = 2027) -> list[dict]:
    """Rockets that go up and burst again and again: where, how big, what colour and when."""
    r = random.Random(seed)
    out = []
    for i in range(count):
        rays = []
        size = r.randint(110, 230)
        for k in range(16):
            a = math.tau * k / 16
            far = size if k % 2 == 0 else size * 0.7
            rays.append((round(size * 0.25 * math.cos(a)), round(size * 0.25 * math.sin(a)),
                         round(far * math.cos(a)), round(far * math.sin(a))))
        out.append({"x": r.randint(120, 960), "y": r.randint(220, 1500), "colour": COLOURS[i % len(COLOURS)],
                    "rays": rays, "wait": round(i * 0.37 + r.random() * 0.3, 2),
                    "period": round(2.6 + r.random() * 1.8, 2)})
    return out
