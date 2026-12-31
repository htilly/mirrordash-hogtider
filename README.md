# mirrordash-hogtider

**Högtider**: a [MirrorDash](https://github.com/Menturan/MirrorDash) module for the big Swedish holidays. It
counts down to julafton with four advent candles, to nyårsafton with a clock or rockets, and in the first half of the year to
midsommar with a midsommarstång.

![Third advent: three candles lit](screenshot.png)

One wide row: the candles at one end, a star at the other and the count between them.

- **Advent:** one more candle is lit each Sunday and burns down from then on, wearing the wax that has run, so
  the four always stand as a staircase. The small line names the next advent (*2:a advent på söndag*) or says
  that today is one.
- **Julafton:** *Idag är det julafton!*, all four candles lit.
- **25–30 December:** a clock stands where the candles stood, five minutes closer to midnight each day, counting
  down to nyårsafton. *God jul!*, then *God fortsättning!* Set **New Year Countdown** to *Rockets* for six rockets
  instead, a little larger than the clock: one goes up each day, and those left standing are the days to go.
- **Nyårsafton:** fireworks across the row, and the hours to midnight (*5 timmar till 2027*), then the minutes.
- **The finale:** add a second instance and place it in the **Foreground**. It stays invisible until two minutes
  before the new year, then lays the seconds left over the whole screen, the other cards still showing behind, and at twelve with rockets and *Gott nytt
  år!* for five minutes. It needs no script permission. **Rehearse the Finale** shows a short version at once.
- **1–7 January:** *Gott nytt år!* and the new year in figures.
- **8 January to midsommar:** a midsommarstång, one more thing done to it each week. It starts as snow, then the
  pole goes up, the leaves and rings go on, the flowers come up, and the ribbons go on for the day itself. A sun
  grows where the star hung.
- **The rest of the year:** one dim line, *131 dagar till julafton*, until the row wakes up 60 days before.

The texts are Swedish, as the holidays are. Nothing is fetched: everything follows from the calendar.

When someone steps up to the mirror, a breeze passes through: the flames bend over one after the other, the rings
on the midsommarstång swing out and the star shivers, for a few seconds. It needs a presence sensor (PIR or
mmWave) on the mirror's Hardware tab; without one the row simply never feels a draught.

By default the row is drawn in the mirror's own white and greys: lit candles are white, unlit ones a dim grey.
Set **Look** to *Colour* for warm gold candles and the greens of June.

## Settings

| Setting | Default | What it does |
| :--- | :--- | :--- |
| Look | Mirror grey | The mirror's white and greys, or *Colour*. |
| Show Candles | on | The candles, and what stands in their place: the clock or the rockets after jul, the pole before midsommar. |
| New Year Countdown | Clock | A clock nearing midnight, or *Rockets*: six of them, one fired each day. |
| Show Star | on | The star, the sun before midsommar and the fireworks on nyårsafton. |
| Show the Small Line | on | The line under the count. |
| Animate | on | Flickering flames, swinging rings, a turning sun and rising fireworks. |
| Draughts | on | Now and then a draught makes the flames lean over and gutter for a moment. |
| Drips | on | Now and then melted wax runs down a burning candle. |
| Breeze When Someone Comes | on | A gust through the flames and rings when a presence sensor sees someone (at most every 20 s). |
| Size | 100 % | Shrinks the whole row. |
| When Jul Is Far Off | One dim line | Or *Nothing*: no card until the countdown wakes up. |
| Days Before Julafton *(Advanced)* | 60 | When the full row with the candles appears. |
| Midsommar *(Advanced)* | on | Count down to midsommar after the new year. |
| Days Before Midsommar *(Advanced)* | 8 January | When the pole goes up. |
| Pretend Today Is *(Advanced)* | – | A date to show instead of today, to look at a state. |

### About the motion

The flames flicker and the rings swing without end. That keeps the Raspberry Pi redrawing the screen, and it
can drop frames of a video playing at the same time. Turn **Animate** off for a row that stands still; the
picture is the same. Motion also stops when the system asks for reduced motion.

The draughts, the drips and the rising fireworks come from the module's script, so they only run when the mirror
lets the module run its scripts. Without that, the flames still flicker and nyårsafton gets fireworks that stand
still.

The breeze is plain CSS played once, so it needs no script; it too stops for reduced motion.

## Development

```bash
uv run pytest
uvx mirrordash-sdk validate .
```

`mirrordash_hogtider/core.py` holds the dates and the Swedish words, `draw.py` draws the candles, the clock, the
rockets, the pole, the star and the sun as SVG on the mirror's side, and `templates/widget.html` holds the styles and the
script for what moves. Ported from [MMM-Julafton](https://github.com/htilly/MMM-Julafton), its MagicMirror²
sibling. The tests are its tests.
