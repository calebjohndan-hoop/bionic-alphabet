# Analysis plan

Written and uploaded before the main analysis was run. Anything changed later is listed at the bottom under "Changes to the plan", with the reason.

## Question

A retinal implant does not draw neat dots. Each electrode also sets off nerve fibres that run past it, so the person sees a streak, and the streak is different in every eye. If we design 26 symbols that are easy to tell apart through an implant, **does each eye need its own set, or does one set work for everyone?**

Lesner and Beyeler (SymbolSight, 2026) showed in simulation that swapping letters for easier symbols helps. They used one generic eye and named user-specific maps and personal codebooks as future work. That is the part tested here.

## Eyes

Four eyes, using the published values for four people with Argus implants (Beyeler et al. 2019, Tables 2 and 3).

| Eye | rho (um) | lambda (um) | Array centre (um) | Rotation (deg) | Optic disc (deg) |
|---|---|---|---|---|---|
| 1 | 410 | 1190 | -651, -707 | -49.3 | 14.0, 2.40 |
| 2 | 315 | 500 | -1331, -850 | -28.4 | 16.2, 1.38 |
| 3 | 144 | 1414 | -2142, 102 | -53.9 | 17.7, 1.45 |
| 4 | 437 | 1420 | -1807, 401 | -22.1 | 16.3, 2.37 |

All four are simulated with the 60-electrode Argus II layout. Person 1 really had the older 16-electrode Argus I, so Eye 1 is "that retina with the later device".

## Model of what is seen

The axon map model (Beyeler et al. 2019) in the form used by the open-source package pulse2percept: at each point, the strongest response along the nerve fibre that starts there, where each electrode adds amp x exp(-d^2 / 2 rho^2) x exp(-s^2 / 2 lambda^2). Our own code must match pulse2percept on test patterns before anything else is run. Every picture is scaled so its brightest point is 1.

## Alphabets compared

1. **Latin**: capital letters in a geometric sans font, six electrodes tall.
2. **Braille**: six dots, two electrodes apart.
3. **Personal**: 26 symbols chosen for that eye.
4. **Shared**: 26 symbols chosen for the other three eyes and never tuned on the eye being tested.
5. **Borrowed**: another single eye's personal set.

Sets 3 to 5 are picked from the same pool of about 4,000 connected stroke shapes, 4 to 14 electrodes each, all fully on.

## Reader

An ideal reader who has learned what each symbol looks like through that eye, looking at a picture with random noise added. It picks the closest of the 26.

The noise level is the only free number. It is set so that the average over the four eyes on the letters L T E J F H I U equals 72.3%, the score of 21 real Argus II users (da Cruz et al. 2013).

**Check against people.** With the noise fixed, we predict the other two letter groups from the same trial, which were 55.0% (A Z Q V N W O C D M) and 51.7% (K R G X B Y S P). We report how close we get, good or bad.

## Main measure and decision rule

**Noise tolerance**: the noise level at which 26-way accuracy falls to 72.3%. We use this and not plain accuracy, because plain accuracy may hit 100% for every designed set.

- If the shared set keeps **at least 90%** of the personal set's noise tolerance, averaged over the four eyes, we say one alphabet is enough.
- If it keeps less, we say eyes need their own.

Four eyes are too few for a p value, so we show all four and give none.

## Second question

Which measurement of a person matters most? Using 40 made-up eyes drawn evenly from the range of the four real ones, we design each eye's set with one thing wrong at a time (rho, lambda, or implant position and rotation, replaced by the average) and record how much noise tolerance is lost.

## Checks that could break the result

- Seen shape reduced to on or off (cut at 1/e), as in the 2019 paper
- A reader who does not know exactly where the symbol will appear
- The different implant positions stored in pulse2percept
- One in ten electrodes dead

## What this cannot show

It is a simulation. No implant user has been tested. (Added Dec 29, after the analysis: In a first informal test, three sighted friends identified 36 of 60 simulated symbols (60%) and 33 of 60 normal letters (55%). Two did better with symbols and one did worse. This is too few people to draw a conclusion, and none were implant users. Each saw 20 letters and 20 symbols in mixed order through person 1's simulated eye at noise 0.5, and picked each from 8 pictures.) It does not model fading, flicker, eye movement or learning, and it is not advice for anyone with an implant.

## Changes to the plan

Added after the main result was known.

- **The set shown on the page.** The main test let symbols differ only by where they sit on the implant, and six of the 26 came out as the same horizontal line at different heights. That is fine for a simulated reader but unlikely to work for a person whose eyes move. We first tried moving every picture to its centre (`no_position_clue` in results/checks.json). That still gave near twins, three tents and three Vs. So we added `science/shapes.py`: two symbols count as different only if they differ after sliding one over the other to their best match, and the reader allows the symbol to be up to four degrees away in any direction. It uses the first 1,000 shapes of the pool and a one-degree grid, for speed. The main result is still the one from the planned test.
- **Extra checks**: the two above, and smoothing across the horizontal midline, which newer versions of pulse2percept do by default.
- **The 40 made-up eyes** use a one-degree picture grid, not half a degree, for speed. On the four real eyes the two grids give the same share kept to within one percentage point.
- **The unsure reader**: the plan did not say how unsure. We used up to one degree in any direction.
- **A correction.** The question above says SymbolSight used "one generic eye". That is wrong. It used three generic levels of distortion, and no individual person's eye. The gap we test is the same.
- **Two later checks.** `science/shapes_virtual.py` tries the alphabet shown on the page in the 40 made-up eyes. We also recomputed the main result with pulse2percept's own pictures and a separately written reader, with five different sets of random noise. The shared sets kept 96.1% to 96.4% on average, and normal letters 48.1% to 48.2%.


## A second plan: broken electrodes (written December 29, before it was run)

**Why.** The first plan broke one in ten electrodes. Real users had far fewer working. Table 1 of da Cruz et al. 2013 lists the electrodes in use for 24 people: 5 to 60 of the 60, 34 on average. A person's own set could be built around their broken electrodes. A shared set can't. So this is the fairest way we know to make the shared set lose.

**Made-up users.** Each of the four eyes with each of the 24 electrode counts, 96 in all. Which electrodes work is not published, so they are drawn at random (seed 2026).

**Sets.**
1. Normal letters.
2. Shared: the main-test set made without that eye, unchanged, all electrodes assumed working.
3. Personal, map known: picked again from the same 4,000 shapes for that eye with its working electrodes known.

**Measure.** Noise tolerance as in the main test (26 choices, 72.3%), one-degree picture grid. A user for whom even set 3 can't reach 72.3% without noise is counted as "no alphabet works" and left out of the average. We say how many.

**Rule, fixed now.** If the shared set keeps at least 90% of set 3 on average, one alphabet is enough even with broken electrodes. If not, we say so in the summary, and give the result for 40 or more, 20 to 39 and under 20 working electrodes.

## A third plan: is it the eye, or the electrodes? (written December 29, before it was run)

**What we had already seen.** The second plan was still running, with 47 of 96 made-up users done. The shared set was clearly falling below 90% of the personal set for people with few working electrodes. So we expect the answer to the second plan to be no.

**Question.** The personal set there knows two things: how this eye smears light, and which electrodes work. Which one matters? Measuring the eye takes long sessions of a person drawing what they see. Which electrodes work is something the device's own checks can show.

**One more set.** 4. **Electrodes known, eye not known**: picked from the same 4,000 shapes using this person's working electrodes, but the pictures from the other three eyes. It never uses the eye it is tested on.

Same 96 made-up users, same broken electrodes, same measure and same share of the personal set.

**Rule, fixed now.** If set 4 keeps at least 90% of the personal set on average, we say: an alphabet should be fitted to the implant's working electrodes, and the eye does not need to be measured. If not, we say both matter.

## What the second and third plans found

- **Second plan: the rule failed.** With real electrode counts the shared set kept 78.4% of the personal set on average, so one fixed alphabet is not enough. It kept 93.1% with 40 or more working electrodes, 83.2% with 20 to 39, and 40.4% with fewer than 20.
- **Third plan: the rule passed.** The set that knew the working electrodes, but not the eye, kept 94.9% on average. The four eyes averaged 96%, 97%, 91% and 95%. The worst single user kept 86.7%.
- One of the 96 made-up users (eye 4, 5 electrodes) was left out, as planned, because the personal search found no set that worked. The third set did work for that user, so the search missed one. A search like this never proves that a set is the best.
- **When the plans were public.** The second plan was uploaded before its run (commit d2a43d2). The third was written before its run but uploaded after, because the browser used for uploads went offline.

## Later additions (December 29)

- `science/maker.mjs` and `science/maker.py` test the alphabet maker on the website, for the same 96 users. No rule was fixed for this.
- `science/glimpses.py` looks at why the model misses real people's scores. It was not planned and came after the main result. The first check against people let the reader choose from all 26 letters. The trial was a closed-group test, and scores with the implant off (17.7%, 11.8%, 15.3%), which its authors call chance, fit guessing within a group of 8, 10 or 8. So this script picks from the group.
