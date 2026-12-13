import json
import re
from datetime import date
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from jinja2 import Environment, FileSystemLoader

from mirrordash_julafton import core, draw, plugin
from mirrordash_julafton.plugin import JulaftonModule

PACKAGE = Path(plugin.__file__).parent
SCHEMA = json.loads((PACKAGE / "config_schema.json").read_text())
DEFAULTS = {key: prop["default"] for key, prop in SCHEMA["properties"].items() if "type" in prop}
TEMPLATE = Environment(loader=FileSystemLoader(PACKAGE / "templates"), autoescape=True).get_template("widget.html")


def make_module(**settings):
    module = JulaftonModule({**DEFAULTS, **settings})
    module.render_template = MagicMock(side_effect=lambda name, **context: context)
    return module


async def shown(day: str, **settings):
    with patch.object(core, "today_in", return_value=date.fromisoformat(day)):
        return await make_module(**settings).render()


async def html(day: str, **settings) -> str:
    """The card's markup, without its stylesheet and script, which name every class there is."""
    context = await shown(day, **settings)
    page = TEMPLATE.render(translations={"title": "Julafton"}, show_header=False, heading="", **context)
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
