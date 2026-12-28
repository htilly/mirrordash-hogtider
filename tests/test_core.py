"""Ported from MMM-Julafton's test/core.test.js."""
from datetime import date, datetime, timedelta, timezone

from mirrordash_hogtider import core


def d(text: str) -> date:
    return date.fromisoformat(text)


def view(day: str, **options) -> core.View:
    return core.compute_view(d(day), **options)


def days(start: date, end: date, step: int = 1):
    while start < end:
        yield start
        start += timedelta(days=step)


# ── Dates ──

def test_days_between_crosses_month_year_and_leap_day():
    assert core.days_between(d("2026-11-27"), d("2026-12-24")) == 27
    assert core.days_between(d("2026-12-24"), d("2026-11-27")) == -27
    assert core.days_between(d("2027-12-25"), d("2028-12-24")) == 365
    assert core.days_between(d("2026-12-25"), d("2027-12-24")) == 364
    assert core.days_between(d("2027-03-27"), d("2027-03-29")) == 2  # over the change to summer time
    assert core.days_between(d("2027-10-30"), d("2027-11-01")) == 2


# ── Advents ──

def test_first_advent_always_falls_between_27_november_and_3_december():
    for y in range(2020, 2061):
        first = core.advents_of(y)[0]
        assert date(y, 11, 27) <= first <= date(y, 12, 3), y
        assert core.is_sunday(first), y


def test_the_four_advents_are_consecutive_sundays_ending_on_the_last_before_julafton():
    for y in range(2020, 2061):
        a = core.advents_of(y)
        assert len(a) == 4
        assert all(core.days_between(a[i - 1], a[i]) == 7 for i in range(1, 4))
        assert all(core.is_sunday(x) for x in a)
        assert 0 <= core.days_between(a[3], date(y, 12, 24)) <= 6, y


def test_known_years():
    assert core.advents_of(2026) == [d("2026-11-29"), d("2026-12-06"), d("2026-12-13"), d("2026-12-20")]
    assert core.advents_of(2022) == [d("2022-11-27"), d("2022-12-04"), d("2022-12-11"), d("2022-12-18")]
    assert core.advents_of(2023) == [d("2023-12-03"), d("2023-12-10"), d("2023-12-17"), d("2023-12-24")]
    assert core.advents_of(2028)[3] == d("2028-12-24")


def test_ordinals_are_swedish():
    assert [core.ordinal(n) for n in (1, 2, 3, 4)] == ["1:a", "2:a", "3:e", "4:e"]


# ── The count ──

def test_the_reference_day():
    v = view("2026-11-27")
    assert (v.state, v.days, v.line, v.advent_line) == ("countdown", 27, "27 dagar till julafton", "1:a advent på söndag")
    assert sum(c.lit for c in v.candles) == 0


def test_the_day_before_is_singular():
    v = view("2026-12-23")
    assert (v.days, v.line) == (1, "1 dag till julafton")


def test_julafton_says_idag_and_does_not_count():
    v = view("2026-12-24")
    assert (v.state, v.days, v.line, v.advent_line) == ("julafton", 0, "Idag är det julafton!", "God jul!")
    assert sum(c.lit for c in v.candles) == 4 and v.show_candles


def test_julafton_that_is_also_fourth_advent_says_so():
    v = view("2023-12-24")
    assert (v.state, v.advent_line) == ("julafton", "Idag är det även 4:e advent")
    assert sum(c.lit for c in v.candles) == 4


def test_between_julafton_and_new_year_it_counts_to_nyarsafton():
    juldagen = view("2026-12-25")
    assert (juldagen.state, juldagen.target, juldagen.days) == ("after", d("2026-12-31"), 6)
    assert (juldagen.line, juldagen.advent_line) == ("6 dagar till nyårsafton", "God jul!")
    assert (juldagen.show_candles, juldagen.candles) == (False, [])
    assert view("2026-12-28").advent_line == "God fortsättning!"
    assert view("2026-12-30").line == "1 dag till nyårsafton"
    assert juldagen.clock.minutes_to_twelve == 30
    assert view("2026-12-30").clock.minutes_to_twelve == 5
    assert view("2026-12-31").clock.minutes_to_twelve == 0
    assert view("2026-12-24").clock is None and view("2027-01-01").clock is None
    eve = view("2026-12-31")
    assert (eve.state, eve.line, eve.advent_line) == ("nyarsafton", "Idag är det nyårsafton!", "Gott nytt år!")


def test_nyarsafton_counts_the_hours_and_then_the_minutes():
    def line(minutes):
        return view("2026-12-31", minutes_left=minutes).line
    assert line(1440) == "24 timmar till 2027"
    assert (line(330), line(329)) == ("6 timmar till 2027", "5 timmar till 2027")  # to the nearest hour
    assert (line(89), line(60)) == ("1 timme till 2027", "1 timme till 2027")
    assert (line(59), line(1)) == ("59 minuter till 2027", "1 minut till 2027")
    assert view("2026-12-31", minutes_left=300).advent_line == "Idag är det nyårsafton!"
    assert view("2026-12-30", minutes_left=300).line == "1 dag till nyårsafton"


def test_minutes_to_midnight_follow_the_time_zone():
    from datetime import datetime, timezone
    now = datetime(2026, 12, 31, 22, 59, 30, tzinfo=timezone.utc)
    assert core.minutes_to_midnight("Europe/Stockholm", now) == 1
    assert core.minutes_to_midnight("UTC", now) == 61
    assert core.minutes_to_midnight("Nowhere/Else", now) == 1


def test_a_week_of_gott_nytt_ar_with_or_without_midsommar():
    for options in ({}, {"midsommar": False}):
        for day in ("2027-01-01", "2027-01-04", "2027-01-07"):
            v = view(day, **options)
            assert (v.state, v.line, v.advent_line, v.show_candles) == ("nyar", "Gott nytt år!", None, False), day
    quiet = view("2027-01-08", midsommar=False)
    assert (quiet.state, quiet.line) == ("quiet", "350 dagar till julafton")


def test_quiet_in_august_awake_in_late_october():
    assert view("2027-08-15").state == "quiet"
    assert (view("2027-10-24").state, view("2027-10-24").days) == ("quiet", 61)
    assert (view("2027-10-25").state, view("2027-10-25").days) == ("countdown", 60)


def test_wake_up_days_is_configurable_and_the_day_it_names_is_awake():
    assert view("2026-11-27", wake_up_days=27).state == "countdown"
    assert view("2026-11-27", wake_up_days=26).state == "quiet"
    assert view("2026-03-01", wake_up_days=400, midsommar=False).state == "countdown"
    assert view("2026-12-23", wake_up_days=0).state == "quiet"


# ── The advent line ──

def test_the_advent_line_names_the_next_advent_and_todays():
    assert view("2026-11-22").advent_line == "1:a advent om 7 dagar"
    assert view("2026-11-23").advent_line == "1:a advent på söndag"
    assert view("2026-11-29").advent_line == "Idag är det 1:a advent"
    assert view("2026-11-30").advent_line == "2:a advent på söndag"
    assert view("2026-12-06").advent_line == "Idag är det 2:a advent"
    assert view("2026-12-13").advent_line == "Idag är det 3:e advent"
    assert view("2026-12-20").advent_line == "Idag är det 4:e advent"


def test_after_fourth_advent_it_talks_about_the_candles():
    assert view("2026-12-21").advent_line == "Alla fyra ljusen brinner"
    assert view("2026-12-23").advent_line == "Alla fyra ljusen brinner"


def test_never_pa_sondag_about_a_sunday_a_full_week_away():
    for y in range(2020, 2041):
        advents = core.advents_of(y)
        for day in days(advents[0] - timedelta(days=20), date(y, 12, 24)):
            line = core.advent_line(day, advents)
            if "på söndag" in line:
                nxt = next(a for a in advents if a > day)
                assert core.days_between(day, nxt) <= 6, (day, line)


# ── Candles ──

def test_one_more_candle_is_lit_on_each_advent():
    def lit(day):
        return sum(c.lit for c in view(day).candles)
    assert [lit(x) for x in ("2026-11-28", "2026-11-29", "2026-12-05", "2026-12-06", "2026-12-13", "2026-12-20",
                             "2026-12-24")] == [0, 1, 1, 2, 3, 4, 4]


def test_unlit_candles_stand_full_lit_ones_burn_down_in_order():
    assert [c.height for c in view("2026-11-28").candles] == [1, 1, 1, 1]
    eve = view("2026-12-24").candles
    assert all(eve[i].height > eve[i - 1].height for i in range(1, 4))
    assert (eve[0].days_lit, eve[3].days_lit) == (25, 4)
    assert eve[0].height > core.MIN_HEIGHT


def test_a_candle_never_burns_out():
    assert core.candle_height(0) == 1
    assert core.candle_height(7) == 1 - core.BURN_PER_WEEK
    assert core.candle_height(1000) == core.MIN_HEIGHT
    assert core.candle_height(27) > core.MIN_HEIGHT


def test_the_candle_model_carries_its_own_advent_date():
    candles = view("2026-12-14").candles
    assert [c.date for c in candles] == core.advents_of(2026)
    assert [c.index for c in candles] == [1, 2, 3, 4]


# ── The sweep ──

def test_every_day_of_twenty_years_produces_a_sane_view():
    states = set()
    for day in days(d("2024-01-01"), d("2044-01-01")):
        v = core.compute_view(day)
        states.add(v.state)
        assert v.line and v.days >= 0, day
        assert v.target > day or v.state in ("julafton", "midsommar", "nyarsafton", "nyar"), day
        assert (v.pole is not None) == (v.season == "midsommar"), day
        assert len(v.candles) == (4 if v.show_candles else 0), day
        if v.state == "countdown":
            assert v.days == core.days_between(day, date(day.year, 12, 24))
    assert sorted(states) == ["after", "countdown", "julafton", "midsommar", "midsommar-countdown", "nyar",
                              "nyarsafton", "quiet"]


# ── Midsommar ──

def test_midsommarafton_is_the_friday_on_19_25_june():
    for y in range(2020, 2061):
        eve = core.midsommarafton_of(y)
        assert eve.weekday() == 4 and date(y, 6, 19) <= eve <= date(y, 6, 25), y
    assert core.midsommarafton_of(2026) == d("2026-06-19")
    assert core.midsommarafton_of(2027) == d("2027-06-25")
    assert core.midsommarafton_of(2028) == d("2028-06-23")


def test_the_midsommar_countdown_starts_on_8_january_and_names_the_eve():
    assert view("2027-01-07").state == "nyar"
    first = view("2027-01-08")
    assert (first.state, first.season, first.days) == ("midsommar-countdown", "midsommar", 168)
    assert (first.line, first.advent_line) == ("168 dagar till midsommar", "Midsommarafton är fredag 25 juni")
    assert (first.show_candles, first.pole.dressed) == (False, 0)
    assert view("2027-06-19").advent_line == "Midsommarafton är på fredag"
    before = view("2027-06-24")
    assert (before.line, before.advent_line) == ("1 dag till midsommar", "Midsommarafton är i morgon")


def test_midsommar_wake_up_days_overrides_8_january():
    assert view("2027-04-25", midsommar_wake_up_days=60).state == "quiet"
    first = view("2027-04-26", midsommar_wake_up_days=60)
    assert (first.line, first.pole.dressed) == ("60 dagar till midsommar", 0)
    assert view("2027-06-25", midsommar_wake_up_days=60).pole.dressed == 1


def test_the_eve_and_midsommardagen_have_no_number_and_then_it_is_over():
    eve = view("2027-06-25")
    assert (eve.state, eve.line, eve.advent_line, eve.pole.dressed) == (
        "midsommar", "Idag är det midsommarafton!", "Glad midsommar!", 1)
    assert eve.pole.on == core.POLE_STEPS
    day = view("2027-06-26")
    assert (day.state, day.line, day.pole.dressed) == ("midsommar", "Glad midsommar!", 1)
    after = view("2027-06-27")
    assert (after.state, after.season, after.pole) == ("quiet", "jul", None)


def test_the_poles_steps_are_done_in_order_and_never_undone():
    assert len(set(core.POLE_STEPS)) == len(core.POLE_STEPS)
    prev = core.pole_model(168, 168)
    assert (prev.dressed, prev.on) == (0, [])
    for n in range(167, -1, -1):
        p = core.pole_model(n, 168)
        assert p.step >= prev.step
        assert p.on == core.POLE_STEPS[:p.step]
        assert ("ribbons" in p.on) == (n == 0)
        prev = p
    assert prev.on == core.POLE_STEPS


def test_exactly_one_new_thing_happens_to_the_pole_every_week_every_year():
    for y in range(2024, 2061):
        eve = core.midsommarafton_of(y)
        later = core.compute_view(eve).pole.step
        assert later == len(core.POLE_STEPS)
        day = eve - timedelta(days=7)
        while day >= date(y, 1, 8):
            pole = core.compute_view(day).pole
            assert pole.step == later - 1, day
            assert core.compute_view(day + timedelta(days=6)).pole.step == pole.step, day
            later = pole.step
            day -= timedelta(days=7)
        assert later <= 1, y
        assert core.compute_view(date(y, 1, 8)).pole.step == 0, y


def test_a_shorter_season_takes_the_same_steps_in_bigger_strides():
    steps = [core.pole_model(n, 60).step for n in range(60, -1, -1)]
    assert steps[0] == 0 and steps[60] == len(core.POLE_STEPS)
    assert steps == sorted(steps)


def test_midsommar_can_be_switched_off_and_never_touches_jul():
    assert view("2027-06-20", midsommar=False).state == "quiet"
    assert view("2027-06-25", midsommar=False).line == "182 dagar till julafton"
    assert view("2026-12-13").season == "jul"


def test_today_is_a_calendar_date_in_the_given_zone():
    late = datetime(2026, 12, 23, 23, 30, tzinfo=timezone.utc)
    assert core.today_in("Europe/Stockholm", late) == d("2026-12-24")
    assert core.today_in("UTC", late) == d("2026-12-23")
