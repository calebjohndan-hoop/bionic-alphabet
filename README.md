# Bionic Alphabet

**Does each bionic eye need its own alphabet? In simulation, no. What matters is which electrodes still work, not whose eye it is. An alphabet that knows only the working electrodes handles 95% as much noise as one made for that person.**

[Try the live demo](https://calebjohndan-hoop.github.io/bionic-alphabet/) | [Read the paper (4 pages)](docs/paper.pdf) | [See the plan written before the results](ANALYSIS.md)

![The letter R and its new symbol, as four people with retinal implants would see them](docs/eyes.png)

## The question

A retinal implant doesn't draw neat dots. Each electrode also sets off nerve fibres running past it, so the person sees a streak, and the streaks differ in every eye. Lesner and Beyeler (SymbolSight, 2026) showed in simulation that easier symbols beat normal letters. They used three generic levels of blur, not any real person's eye, and left user-specific maps as future work. This project tests that open part, using the published measurements of four real implant users.

## Results

**1. With every electrode working, one alphabet is enough.** A shared set, made without the eye it is tested on, handles 96% as much noise as a set made for that eye. Normal letters handle 48%.

**2. With broken electrodes, it isn't.** Real users had 5 to 60 of 60 electrodes in use, 34 on average (da Cruz 2013, Table 1). In 96 made-up users with those counts, the shared set kept 78%. That fails the 90% rule we fixed first.

**3. The fix needs the implant's settings, not the eye.** Sets picked from the list of working electrodes, never using the eye they were tested on, kept 95%.

| Working electrodes | Knows the electrodes, not the eye | One shared set | Normal letters |
|---|---|---|---|
| 40 to 60 | 95% | 93% | 48% |
| 20 to 39 | 94% | 83% | 46% |
| 5 to 18 | 95% | 40% | 24% |
| All 95 users | 95% | 78% | 42% |

(One of the 96 users was left out, as planned, because the personal search found no set that worked.)

The website has a tool that makes an alphabet for any set of working electrodes. Tested on the same users, its sets handled 1.6 to 2.6 times as much noise as normal letters for everyone with 20 or more working electrodes.

### Checks on the first result

Noise tolerance, as a share of a set made for that eye:

| Test | Shared set, average | Shared set, worst eye | Normal letters |
|---|---|---|---|
| Main result | 96% | 91% | 48% |
| Symbol can land up to one degree off | 97% | 90% | 50% |
| Symbol can land up to four degrees off, and symbols must differ in shape | 97% | 92% | 63% |
| One in ten electrodes dead | 96% | 90% | 49% |
| Picture only on or off | 98% | 95% | 61% |
| Other published implant positions | 96% | 91% | 49% |
| Midline edge smoothed | 95% | 90% (89.8) | 47% |

The set made for the four real eyes also kept 97.5% on average in 40 made-up eyes. The exact alphabet on the site, tested with the strictest reader, beat normal letters in all 40 of those eyes, by 1.3 to 1.7 times.

**Where the model is wrong.** With noise set to match real Argus II users on straight letters (72%), a reader who sees whole letters predicts 74% on slanted and round letters. Real users scored 55%. Part of the reason is the test itself: its letters were about 23 electrodes tall, and the implant has 6 rows. A reader given 100 small glimpses predicts 64%. So use these numbers to rank alphabets, not to forecast how well a person would read.

## Run it

The site needs no build step, server or keys.

```
npm start            # open http://localhost:8000
npm test             # browser model against the Python model
```

To repeat the science (Python 3.10 or newer, and gcc):

```
pip install -r requirements.txt
python tests/test_model.py    # our model against pulse2percept
python tests/test_reader.py   # the reader against cases with known answers
python tests/recheck_main.py  # main result again with pulse2percept and a second reader
python tests/recheck_broken.py  # broken-electrode result again with a second reader, about 5 minutes
python science/study.py       # main result, about 1 minute
python science/checks.py      # robustness checks, about 6 minutes
python science/shapes.py      # strictest check and the 26 symbols, about 6 minutes
python science/virtual.py     # 40 made-up eyes, about 20 minutes
python science/shapes_virtual.py  # the site's alphabet in those eyes, about 13 minutes
python science/broken.py      # broken electrodes, about 6 minutes
python science/electrodes_known.py  # electrodes known, eye not, about 14 minutes
node science/maker.mjs && python science/maker.py  # the site's alphabet maker, about 11 minutes
python science/broken_summary.py  # puts the last three together
python science/glimpses.py    # why the model misses people's scores, about 5 minutes
python science/export.py      # numbers for the site
python science/figures.py     # pictures for the site (also needs matplotlib)
python science/paper_figures.py  # figures for the paper, then: cd paper && pdflatex paper.tex
```

## What is where

| Path | What it is |
|---|---|
| `science/axonmap.py` | What a person sees, from the published equations |
| `science/alphabets.py` | Letters, braille and the pool of new shapes |
| `science/reader.py` | The simulated reader and the symbol picker |
| `results/` | Every number behind the paper and the site |
| `docs/alphabet.csv` | The 26 symbols: which electrodes to switch on for each letter |
| `docs/js/make.js` | The alphabet maker for broken electrodes |
| `docs/` | The website. `docs/js/model.js` runs the same model live |
| `ANALYSIS.md` | The plan, uploaded first, and every change to it |

## Limits

Simulation only. In a first informal test, three sighted friends identified 36 of 60 simulated symbols (60%) and 33 of 60 normal letters (55%). Two did better with symbols and one did worse. This is too few people to draw a conclusion, and none were implant users. Each saw 20 letters and 20 symbols in mixed order through person 1's simulated eye at noise 0.5, and picked each from 8 pictures. Which electrodes fail is a guess: they were broken at random. Four eyes is a small group, and person 1 really had an older 16 electrode implant. Fading, flicker, eye movement and learning are left out. This is not medical advice.

## Sources

- Beyeler and others 2019, [a model of ganglion axon pathways](https://doi.org/10.1038/s41598-019-45416-4). The four eyes (Tables 2 and 3) and the axon map model
- [pulse2percept](https://github.com/pulse2percept/pulse2percept) (BSD 3-Clause), used only to check our model, and for the second set of implant positions
- da Cruz and others 2013, [letter reading with Argus II](https://doi.org/10.1136/bjophthalmol-2012-301525)
- Lesner and Beyeler 2026, [SymbolSight](https://arxiv.org/abs/2601.17326)
- Lauritzen and others 2012, [visual braille with a retinal implant](https://doi.org/10.3389/fnins.2012.00168)
- Jansonius and others 2009, [nerve fibre paths](https://doi.org/10.1016/j.visres.2009.04.029)
- Watson 2014, [visual angle to retina](https://doi.org/10.1167/14.7.15)
- Fonts: [Jost](https://github.com/indestructible-type/Jost) and [Atkinson Hyperlegible Next](https://www.brailleinstitute.org/freefont/), SIL Open Font License (texts in `docs/fonts/`)

## AI use

I researched this together with Claude and used Claude for coding. The full AI use note is on the Devpost page.

MIT licence for the code.
