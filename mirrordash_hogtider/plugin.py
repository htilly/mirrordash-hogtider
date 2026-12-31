import logging
import time
from datetime import date, datetime, timedelta

from mirrordash_hogtider import core, draw, finale

logger = logging.getLogger("mirrordash.modules.mirrordash_hogtider")
BREEZE_PAUSE = 20  # seconds: the least time between two gusts


class HogtiderModule:
    # Keeps pytest from collecting this class as a test
    __test__ = False

    def __init__(self, config):
        # The mirror adds self.render_template and self.translate after __init__.
        self.config = config
        self.name = "mirrordash_hogtider"
        # Nothing is fetched: drawn every minute, so the day changes at midnight. The same HTML isn't sent
        # again, so the candles and their flames are only redrawn when the day changes.
        self.interval = 60
        self.timezone = config.get("globals", {}).get("timezone", "Europe/Stockholm")
        wake = config["midsommar_wake_up_days"]
        self.options = {
            "wake_up_days": config["wake_up_days"],
            "midsommar": config["midsommar"],
            "midsommar_wake_up_days": wake if wake > 0 else None,  # 0: from 8 January
        }
        # The breeze: someone in front of the mirror (a presence sensor on the Hardware tab) sends a gust through
        # the flames once. breezes counts them, so two in a row still differ and are both drawn.
        self.listening = False
        self.breezes = 0
        self.breeze_pending = False
        self.last_breeze = -BREEZE_PAUSE
        # An instance in the Foreground is the new-year finale and nothing else
        self.finale = config.get("position") == "foreground"
        self.finale_html = None  # drawn once: sending it again unchanged keeps its animation running
        self.finale_year = None
        self.started = self.now()

    async def on_motion(self, data) -> None:
        """hardware.motion: {"motion": bool, "sensor": ...}, when presence starts or stops."""
        if not (isinstance(data, dict) and data.get("motion")):
            return
        now = time.monotonic()
        if now - self.last_breeze < BREEZE_PAUSE:
            return  # someone standing and moving in front of it gets one gust, not a gale
        self.last_breeze = now
        self.breezes += 1
        self.breeze_pending = True
        changed = getattr(self, "changed", None)  # the mirror's: set, and render() runs again at once
        if changed is not None:
            changed.set()

    def today(self) -> date:
        pretend = (self.config.get("debug_date") or "").strip()
        if pretend:
            try:
                return date.fromisoformat(pretend)
            except ValueError:
                logger.warning(f"'Pretend Today Is' isn't a date: {pretend}")
        return core.today_in(self.timezone)

    def now(self) -> datetime:
        return datetime.now(finale.zone_of(self.timezone))

    def render_finale(self) -> str:
        """Nothing until two minutes to the new year, then the countdown and the rockets. The interval is set
        so that the next render falls on the start and on the end."""
        now = self.now()
        start, midnight, end = finale.window(now, self.config["finale_minutes"])
        countdown = finale.COUNTDOWN
        if self.config["finale_test"]:  # a rehearsal, once, from when the setting was saved
            test_end = self.started + timedelta(seconds=finale.TEST_COUNTDOWN + finale.TEST_AFTER)
            if now < test_end:
                start, end, countdown = self.started, test_end, finale.TEST_COUNTDOWN
                midnight = start + timedelta(seconds=countdown)
        if not start <= now < end:
            self.finale_html = self.finale_year = None
            wait = (start - now).total_seconds()
            self.interval = min(60.0, wait) if wait > 0 else 60
            return ""
        self.interval = max(1.0, (end - now).total_seconds())
        year = finale.new_year_near(now).year
        if self.finale_html is None or self.finale_year != year:
            self.finale_year = year
            self.finale_html = self.render_template(
                "finale.html",
                year=year,
                numbers=finale.seconds(now, midnight, countdown),
                bursts=finale.bursts(),
                to_midnight=round((midnight - now).total_seconds(), 2),
                begin=round((start - now).total_seconds(), 2),
                total=round((end - start).total_seconds(), 2),
                grey=self.config["look"] == "grey",
            )
        return self.finale_html

    def listen(self) -> None:
        """Subscribed from render(), which runs on the mirror's event loop, so the callback lands on it too."""
        bus = self.config.get("event_bus")
        if self.listening or not self.config["breeze"] or bus is None:
            return
        bus.subscribe("hardware.motion", self.on_motion)
        self.listening = True

    async def render(self) -> str:
        if self.finale:
            return self.render_finale()
        self.listen()
        breeze = self.breeze_pending
        self.breeze_pending = False
        # The minutes first: should midnight pass between the two, it is simply the new year
        minutes_left = core.minutes_to_midnight(self.timezone)
        view = core.compute_view(self.today(), minutes_left=minutes_left, **self.options)
        if view.state == "quiet" and self.config["quiet_mode"] == "hidden":
            return ""  # no card at all, until julafton comes within reach

        summer = view.season == "midsommar"
        cfg = self.config
        # The candles' place: candles, the clock or the rockets between jul and nyår, the new year's figures,
        # the pole before midsommar
        left, left_kind = "", "candles"
        if cfg["show_candles"]:
            if summer:
                left, left_kind = draw.pole(view.pole), "pole"
            elif view.clock and cfg["nyar_countdown"] == "rockets":
                # On the eve they have all gone up: the place is left to the fireworks
                left, left_kind = draw.rockets(view.days) if view.days else "", "rockets"
            elif view.clock:
                left, left_kind = draw.clock(view.clock), "clock"
            elif view.state == "nyar":
                left, left_kind = draw.year(view.target.year), "year"
            else:
                left = draw.candles(view.candles if view.show_candles else [])
        right, fireworks = "", ""
        if cfg["show_star"]:
            if view.state == "nyarsafton":
                fireworks = draw.still_fireworks()  # the star's place stays empty; the bursts fill the row
            else:
                right = draw.sun() if summer else draw.star()

        return self.render_template(
            "widget.html",
            view=view,
            summer=summer,
            left=left,
            left_kind=left_kind,
            right=right,
            fireworks=fireworks,
            sun_size=f"{0.62 + 0.38 * view.pole.dressed:.3f}" if summer else None,
            label=self.label(view),
            animate=cfg["animate"],
            drips=cfg["animate"] and cfg["drips"],
            flutter=cfg["animate"] and cfg["flutter"],
            show_advent_line=cfg["show_advent_line"],
            show_candles=cfg["show_candles"],
            scale=cfg["scale_percent"] / 100,
            grey=cfg["look"] == "grey",
            breeze=self.breezes if breeze else 0,
        )

    @staticmethod
    def label(view: core.View) -> str:
        """One sentence for screen readers and for anything that can't see the row."""
        lit = sum(c.lit for c in view.candles)
        candles = f" {lit} av 4 adventsljus tända." if view.show_candles else ""
        advent = f" {view.advent_line}." if view.advent_line else ""
        return f"{view.line}.{advent}{candles}"
