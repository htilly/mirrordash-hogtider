from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from mirrordash_hogtider import finale
from test_plugin import PACKAGE, make_module
from jinja2 import Environment, FileSystemLoader

ZONE = ZoneInfo("Europe/Stockholm")
TEMPLATE = Environment(loader=FileSystemLoader(PACKAGE / "templates"), autoescape=True).get_template("finale.html")
MIDNIGHT = datetime(2027, 1, 1, tzinfo=ZONE)


def at(moment, **settings):
    module = make_module(position="foreground", **settings)
    module.now = lambda: moment
    module.render_template = lambda name, **context: TEMPLATE.render(**context)
    return module


@pytest.mark.asyncio
async def test_hidden_until_two_minutes_before_and_wakes_on_time():
    module = at(MIDNIGHT - timedelta(seconds=150))
    assert await module.render() == ""
    assert module.interval == 30


@pytest.mark.asyncio
async def test_counts_the_seconds_and_keeps_the_same_card():
    module = at(MIDNIGHT - timedelta(seconds=120))
    first = await module.render()
    assert ">120<small>" in first and ">1<small>sekund till 2027" in first and "Gott nytt år!" in first
    module.now = lambda: MIDNIGHT + timedelta(seconds=10)
    assert await module.render() == first
    assert module.interval == 290


@pytest.mark.asyncio
async def test_gone_after_the_rockets():
    assert await at(MIDNIGHT + timedelta(minutes=5)).render() == ""


@pytest.mark.asyncio
async def test_rehearsal_starts_at_once():
    module = at(datetime(2026, 6, 1, tzinfo=ZONE), finale_test=True)
    module.started = module.now()
    html = await module.render()
    assert ">15<small>" in html and ">16<small>" not in html


def test_a_late_start_shows_only_what_is_left():
    numbers = finale.seconds(MIDNIGHT - timedelta(seconds=9.5), MIDNIGHT, 120)
    assert numbers[0] == {"n": 10, "delay": "-0.50"} and numbers[-1]["n"] == 1
