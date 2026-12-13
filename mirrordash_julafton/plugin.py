import logging
from datetime import date

from mirrordash_julafton import core, draw

logger = logging.getLogger("mirrordash.modules.mirrordash_julafton")


class JulaftonModule:
    # Keeps pytest from collecting this class as a test
    __test__ = False

    def __init__(self, config):
        # The mirror adds self.render_template and self.translate after __init__.
        self.config = config
        self.name = "mirrordash_julafton"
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

    def today(self) -> date:
        pretend = (self.config.get("debug_date") or "").strip()
        if pretend:
            try:
                return date.fromisoformat(pretend)
            except ValueError:
                logger.warning(f"'Pretend Today Is' isn't a date: {pretend}")
        return core.today_in(self.timezone)

    async def render(self) -> str:
        view = core.compute_view(self.today(), **self.options)
        if view.state == "quiet" and self.config["quiet_mode"] == "hidden":
            return ""  # no card at all, until julafton comes within reach

        summer = view.season == "midsommar"
        cfg = self.config
        left = ""  # the candles' place: candles, the clock between jul and nyår, the pole before midsommar
        if cfg["show_candles"]:
            if summer:
                left = draw.pole(view.pole)
            elif view.clock:
                left = draw.clock(view.clock)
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
            left_kind="pole" if summer else "clock" if view.clock else "candles",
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
        )

    @staticmethod
    def label(view: core.View) -> str:
        """One sentence for screen readers and for anything that can't see the row."""
        lit = sum(c.lit for c in view.candles)
        candles = f" {lit} av 4 adventsljus tända." if view.show_candles else ""
        advent = f" {view.advent_line}." if view.advent_line else ""
        return f"{view.line}.{advent}{candles}"
