# Bionic Alphabet

**Does each bionic eye need its own alphabet? In simulation, no. One shared set of 26 symbols handles 96% as much noise as a set made for that eye. Normal letters handle 48%.**

[Try the live demo](https://calebjohndan-hoop.github.io/bionic-alphabet/) | [Read the paper (4 pages)](docs/paper.pdf) | [See the plan written before the results](ANALYSIS.md)

![The letter R and its new symbol, as four people with retinal implants would see them](docs/eyes.png)

## The question

A retinal implant doesn't draw neat dots. Each electrode also sets off nerve fibres running past it, so the person sees a streak, and the streaks differ in every eye. Lesner and Beyeler (SymbolSight, 2026) showed in simulation that easier symbols beat normal letters. They used three generic levels of blur, not any real person's eye, and left user-specific maps as future work. This project tests that open part, using the published measurements of four real implant users.

## Results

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

The rule, fixed first, was that 90% on average means one alphabet is enough. The set made for the four real eyes also kept 97.5% on average in 40 made-up eyes. The exact alphabet on the site, tested with the strictest reader, beat normal letters in all 40 of those eyes, by 1.3 to 1.7 times.

**Where the model is wrong.** With noise set to match real Argus II users on straight letters (72.3%), it predicts 78.0% on slanted and round letters. Real users scored 55.0%. So use these numbers to rank alphabets, not to forecast how well a person would read.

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
python science/study.py       # main result, about 1 minute
python science/checks.py      # robustness checks, about 6 minutes
python science/shapes.py      # strictest check and the 26 symbols, about 6 minutes
python science/virtual.py     # 40 made-up eyes, about 20 minutes
python science/shapes_virtual.py  # the site's alphabet in those eyes, about 13 minutes
python science/export.py      # numbers for the site
python science/figures.py     # figures (also needs matplotlib)
```

## What is where

| Path | What it is |
|---|---|
| `science/axonmap.py` | What a person sees, from the published equations |
| `science/alphabets.py` | Letters, braille and the pool of new shapes |
| `science/reader.py` | The simulated reader and the symbol picker |
| `results/` | Every number behind the paper and the site |
| `docs/alphabet.csv` | The 26 symbols: which electrodes to switch on for each letter |
| `docs/` | The website. `docs/js/model.js` runs the same model live |
| `ANALYSIS.md` | The plan, uploaded first, and every change to it |

## Limits

Simulation only. No implant user or any other person has tested these symbols. Four eyes is a small group, and person 1 really had an older 16 electrode implant. Fading, flicker, eye movement and learning are left out. This is not medical advice.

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

I used Claude for research and coding. I chose the idea and reviewed the work.

MIT licence for the code.
