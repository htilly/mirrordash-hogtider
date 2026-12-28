import json
import re
from datetime import date
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from jinja2 import Environment, FileSystemLoader

from mirrordash_hogtider import core, draw, plugin
from mirrordash_hogtider.plugin import HogtiderModule

PACKAGE = Path(plugin.__file__).parent
SCHEMA = json.loads((PACKAGE / "config_schema.json").read_text())
DEFAULTS = {key: prop["default"] for key, prop in SCHEMA["properties"].items() if "type" in prop}
TEMPLATE = Environment(loader=FileSystemLoader(PACKAGE / "templates"), autoescape=True).get_template("widget.html")


def make_module(**settings):
    module = HogtiderModule({**DEFAULTS, **settings})
    module.render_template = MagicMock(side_effect=lambda name, **context: context)
    return module


async def shown(day: str, **settings):
    with patch.object(core, "today_in", return_value=date.fromisoformat(day)):
        return await make_module(**settings).render()


async def html(day: str, **settings) -> str:
    """The card's markup, without its stylesheet and script, which name every class there is."""
    context = await shown(day, **settings)
    page = TEMPLATE.render(translations={"title": "Högtider"}, show_header=False, heading="", **context)
    return page.split("<style>")[0]


# ── What is drawn ──

@pytest.mark.asyncio
async def test_third_advent_three_candles_lit_and_the_star():
    page = await html("2026-12-13")
    assert "Idag är det 3:e advent" in page and "11 dagar till julafton" in page
    assert page.count("julafton-wax--lit") == 3
    assert page.count('class="julafton-flame"') == 3
    assert page.count('class="julafton-wick"') == 1  # the dark fourth candle
    assert "julafton-star-shape" in page
    assert 'aria-label="11 dagar till julafton. Idag är det 3:e advent. 3 av 4 adventsljus tända."' in page


@pytest.mark.asyncio
async def test_before_first_advent_four_dark_candles():
    page = await html("2026-11-27")
    assert page.count('class="julafton-wick"') == 4 and "julafton-flame" not in page


@pytest.mark.asyncio
async def test_the_clock_between_jul_and_nyar():
    page = await html("2026-12-28")
    assert "julafton-clock-rim" in page and "julafton-wax" not in page
    assert "3 dagar till nyårsafton" in page and "God fortsättning!" in page


@pytest.mark.asyncio
async def test_the_rockets_instead_of_the_clock():
    for day, left in (("2026-12-25", 6), ("2026-12-28", 3), ("2026-12-30", 1)):
        page = await html(day, nyar_countdown="rockets")
        assert page.count("julafton-rocket-standing") == left, day
        assert page.count("julafton-burst--") == 6 - left, day
        assert "julafton-row--rockets" in page and "julafton-clock-rim" not in page
    eve = await shown("2026-12-31", nyar_countdown="rockets")
    assert eve["left"] == "" and eve["left_kind"] == "rockets" and eve["fireworks"]  # all gone up
    assert "julafton-wax" in await html("2026-12-13", nyar_countdown="rockets")  # advent keeps its candles


@pytest.mark.asyncio
async def test_the_eve_shows_the_hours_left():
    with patch.object(core, "minutes_to_midnight", return_value=300):
        assert "5 timmar till 2027" in await html("2026-12-31")


@pytest.mark.asyncio
async def test_the_first_week_shows_the_new_year():
    for style in ("clock", "rockets"):
        page = await html("2027-01-03", nyar_countdown=style)
        assert ">2027</text>" in page and "Gott nytt år!" in page and "julafton-holder" not in page


@pytest.mark.asyncio
async def test_nyarsafton_has_still_fireworks_and_an_empty_star():
    context = await shown("2026-12-31")
    assert context["right"] == "" and context["fireworks"].count("julafton-still-burst") == 6
    page = await html("2026-12-31")
    assert 'data-fireworks="true"' in page and "julafton-sky" in page
    assert 'data-fireworks="false"' in await html("2026-12-31", animate=False)


@pytest.mark.asyncio
async def test_the_pole_and_the_sun_before_midsommar():
    context = await shown("2027-05-21")
    assert context["summer"] and context["left_kind"] == "pole"
    assert "julafton-hoop--dressed" in context["left"]  # both rings dressed by week 19
    assert "julafton-sun-disc" in context["right"]
    assert 0.62 < float(context["sun_size"]) < 1
    page = await html("2027-05-21")
    assert "julafton--summer" in page and "--jul-sun-size" in page


@pytest.mark.asyncio
async def test_quiet_is_one_dim_line_or_nothing():
    page = await html("2027-08-15")
    assert "julafton--quiet" in page and "julafton-candles" in page and "<rect" not in page
    assert await shown("2027-08-15", quiet_mode="hidden") == ""


@pytest.mark.asyncio
async def test_the_parts_can_be_turned_off():
    page = await html("2026-12-13", show_candles=False, show_star=False, show_advent_line=False)
    assert "julafton-candles" not in page and "julafton-star" not in page
    assert "julafton-advent" not in page and "11 dagar till julafton" in page


@pytest.mark.asyncio
async def test_animation_settings_reach_the_script():
    page = await html("2026-12-13")
    assert 'data-drips="true"' in page and 'data-flutter="true"' in page and "julafton--animate" in page
    still = await html("2026-12-13", animate=False)
    assert 'data-drips="false"' in still and 'data-flutter="false"' in still and "julafton--animate" not in still
    assert 'data-drips="false"' in await html("2026-12-13", drips=False)


@pytest.mark.asyncio
async def test_size_and_midsommar_settings():
    assert "--jul-scale: 0.55" in await html("2026-12-13", scale_percent=55)
    assert (await shown("2027-04-25", midsommar_wake_up_days=60))["view"].state == "quiet"
    assert (await shown("2027-04-26", midsommar_wake_up_days=60))["view"].state == "midsommar-countdown"
    assert (await shown("2027-03-01"))["view"].state == "midsommar-countdown"  # 0: from 8 January
    assert (await shown("2027-03-01", midsommar=False))["view"].state == "quiet"


@pytest.mark.asyncio
async def test_pretend_today_is():
    assert (await shown("2026-03-01", debug_date="2026-12-24"))["view"].state == "julafton"
    assert (await shown("2026-12-24", debug_date="soon"))["view"].state == "julafton"  # not a date: today


# ── The drawings ──

def test_the_molten_wax_holds_still_through_the_day_and_changes_by_the_next():
    one = core.Candle(1, date(2026, 11, 29), True, 14, core.candle_height(14))
    same = core.Candle(1, date(2026, 11, 29), True, 14, core.candle_height(14))
    next_day = core.Candle(1, date(2026, 11, 29), True, 15, core.candle_height(15))
    args = (20, 24, 100, 60)
    assert draw.molten_wax(*args, one) == draw.molten_wax(*args, same)
    assert draw.molten_wax(*args, one) != draw.molten_wax(*args, next_day)


def test_seeded_is_mulberry32():
    # The first numbers of mulberry32(1), as JavaScript gives them
    rnd = draw.seeded(1)
    assert [round(rnd(), 10) for _ in range(3)] == [0.6270739406, 0.0027357212, 0.52744704]


def test_every_pole_step_draws_something_new():
    before = draw.pole(core.pole_model(168, 168))
    for step in range(1, len(core.POLE_STEPS) + 1):
        drawn = draw.pole(core.Pole(0, 24, step / 24, step, core.POLE_STEPS[:step]))
        assert drawn != before, core.POLE_STEPS[step - 1]
        before = drawn


def test_the_clock_lights_what_is_left_of_the_hour():
    assert 'A64 64 0 0 1' in draw.clock(core.Clock(6, 30))  # half an hour: the short arc
    assert '<circle class="julafton-clock-left"' in draw.clock(core.Clock(0, 0))  # midnight: the whole rim


def test_the_star_has_seven_points():
    points = re.search(r'points="([^"]+)"', draw.star())[1].split()
    assert len(points) == 14


# ── The breeze and the look ──

class Bus:
    def __init__(self):
        self.subscribed = {}

    def subscribe(self, name, callback):
        self.subscribed[name] = callback


@pytest.mark.asyncio
async def test_someone_arriving_sends_one_breeze_through_the_flames():
    import asyncio
    bus = Bus()
    module = make_module(event_bus=bus)
    module.changed = asyncio.Event()
    with patch.object(core, "today_in", return_value=date(2026, 12, 13)):
        assert (await module.render())["breeze"] == 0
        on_motion = bus.subscribed["hardware.motion"]

        await on_motion({"motion": True, "sensor": "pir"})
        assert module.changed.is_set()
        assert (await module.render())["breeze"] == 1
        assert (await module.render())["breeze"] == 0  # once, then still again

        module.changed.clear()
        await on_motion({"motion": False, "sensor": "pir"})  # leaving
        await on_motion({"motion": True, "sensor": "pir"})  # back within 20 s
        assert not module.changed.is_set() and (await module.render())["breeze"] == 0

        module.last_breeze -= plugin.BREEZE_PAUSE
        await on_motion({"motion": True, "sensor": "mmwave"})
        assert (await module.render())["breeze"] == 2  # a new number, so the card is drawn again


@pytest.mark.asyncio
async def test_no_breeze_when_turned_off_or_without_a_bus():
    bus = Bus()
    with patch.object(core, "today_in", return_value=date(2026, 12, 13)):
        await make_module(event_bus=bus, breeze=False).render()
        await make_module().render()  # a preview's module, no bus at all
    assert bus.subscribed == {}


def test_the_breeze_moves_the_flames_and_rings_only_when_asked():
    context = {"view": core.compute_view(date(2026, 12, 13)), "summer": False, "left": draw.candles(
        core.compute_view(date(2026, 12, 13)).candles), "left_kind": "candles", "right": draw.star(), "fireworks": "",
        "sun_size": None, "label": "", "animate": False, "drips": False, "flutter": False, "show_advent_line": True,
        "show_candles": True, "scale": 1, "grey": True}
    still = TEMPLATE.render(translations={}, show_header=False, heading="", breeze=0, **context).split("<style>")[0]
    gust = TEMPLATE.render(translations={}, show_header=False, heading="", breeze=3, **context).split("<style>")[0]
    assert "julafton--gust" not in still and "julafton--gust" in gust and 'data-breeze="3"' in gust
    assert gust.count('class="julafton-gust"') == 3  # one per burning flame
    assert "julafton-gust--ring" in draw.pole(core.pole_model(0, 168))


@pytest.mark.asyncio
async def test_grey_is_the_default_and_colour_a_choice():
    assert "julafton--grey" in await html("2026-12-13")
    assert "julafton--grey" not in await html("2026-12-13", look="colour")
