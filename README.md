# mirrordash-julafton

A [MirrorDash](https://github.com/Menturan/MirrorDash) module that counts down to julafton with four advent
candles, and in the first half of the year to midsommar with a midsommarstång.

![Third advent: three candles lit](screenshot.png)

One wide row: the candles at one end, a star at the other and the count between them.

- **Advent:** one more candle is lit each Sunday and burns down from then on, wearing the wax that has run, so
  the four always stand as a staircase. The small line names the next advent (*2:a advent på söndag*) or says
  that today is one.
- **Julafton:** *Idag är det julafton!*, all four candles lit.
- **25–30 December:** a clock stands where the candles stood, five minutes closer to midnight each day, counting
  down to nyårsafton. *God jul!*, then *God fortsättning!*
- **Nyårsafton:** fireworks across the row.
- **1–7 January:** *Gott nytt år!*
- **8 January to midsommar:** a midsommarstång, one more thing done to it each week. It starts as snow, then the
  pole goes up, the leaves and rings go on, the flowers come up, and the ribbons go on for the day itself. A sun
  grows where the star hung.
- **The rest of the year:** one dim line, *131 dagar till julafton*, until the row wakes up 60 days before.

The texts are Swedish, as the holidays are. Nothing is fetched: everything follows from the calendar.

## Settings

| Setting | Default | What it does |
| :--- | :--- | :--- |
| Show Candles | on | The candles, and what stands in their place: the clock after jul, the pole before midsommar. |
| Show Star | on | The star, the sun before midsommar and the fireworks on nyårsafton. |
| Show the Small Line | on | The line under the count. |
| Animate | on | Flickering flames, swinging rings, a turning sun and rising fireworks. |
| Draughts | on | Now and then a draught makes the flames lean over and gutter for a moment. |
| Drips | on | Now and then melted wax runs down a burning candle. |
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

The colours (gold, flame, the greens of June) are the module's own, deliberately: the candles are the point.

## Development

```bash
uv run pytest
uvx mirrordash-sdk validate .
```

`mirrordash_julafton/core.py` holds the dates and the Swedish words, `draw.py` draws the candles, the clock, the
pole, the star and the sun as SVG on the mirror's side, and `templates/widget.html` holds the styles and the
script for what moves. Ported from [MMM-Julafton](https://github.com/htilly/MMM-Julafton), its MagicMirror²
sibling. The tests are its tests.
