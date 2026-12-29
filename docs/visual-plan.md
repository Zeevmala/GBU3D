# Vesper Hollow: visual improvement loop

**Goal:** close-ups that hold up at 3840x2160 next to a film frame. The benchmark is image quality only; the cast stays original and is never shaped to resemble a real person.

## The loop

1. **Shoot.** `tools/eval/shoot.cjs` renders the same frames with the clock frozen, so any difference comes from the change.
2. **Grade.** Three independent judges score the frames against the rubric. They see images only, never the code or what was changed.
3. **Pick** the lowest-scoring, highest-weight problem that a change can actually fix.
4. **Change** one group of related things.
5. **Compare blind.** Old and new frames are shown as A and B in random order.
6. **Keep or revert.** Keep only if the new frames win and nothing else got clearly worse. Log the result in `docs/visual-log.md`.
7. Repeat. Stop when two rounds in a row gain less than 0.3, which means the approach has hit its ceiling.

## Benchmark (live, in the browser)

The live picture is what counts; saved stills are extra. Every round runs every check. A failed or missing result blocks the change.

| Check | Pass mark | How |
|---|---|---|
| Overall look, live frames | 7.0 | Blind judges |
| Skin, eyes, hair | 7 each | Blind judges |
| Weakest criterion | 6 | Blind judges |
| Desktop drawing size | 1440p, shown up to 4K | Speed test, on a real device |
| Desktop speed | 60 frames a second, 95% of frames within 18.3 ms | Speed test, on a real device |
| Phone speed | 30 frames a second, shown at up to 1080p | Speed test, on a real device |
| Motion | Shimmer no worse than the last kept round in any shot | `tools/eval/motion.cjs` |
| Triangles, any shot | Desktop 4 M at 1440p, phone 3 M at 720p | `tools/eval/gate.cjs` |
| Hair memory | Desktop 150 MB, phone 60 MB | `tools/eval/gate.cjs` |
| Download | 40 MB, single file included | `tools/eval/gate.cjs`, with and without `--packed` |

Speed test: press B, or open the page with `#bench` at the end of the address. It plays seven fixed shots and reports pass or fail for that device. The frame limit has a tenth of slack over 16.7 ms because browsers round and jitter frame times. A software renderer cannot judge speed, so the gate prints it as not measured, never as passed.

## Rubric (0 to 10)

| Score | Meaning |
|---|---|
| 10 | Cannot be told from a photographed film frame |
| 8 | High-end film or offline CG; an expert spots it, most viewers don't |
| 6 | Current top-tier real-time game cinematic |
| 4 | Ordinary game character, clearly CG |
| 2 | Dated or broken, with visible defects |

| Criterion | Weight | Looks at |
|---|---|---|
| Skin | 20 | Pores, wrinkles with real relief, colour variation, soft light scatter, oily highlights |
| Eyes | 15 | Wet highlight, iris depth, lids and lashes, contact shadow |
| Hair | 15 | Individual strands, hairline, brows, beard |
| Head form | 15 | Anatomy, smooth silhouette, expression |
| Costume | 10 | Hat, cloth, seams, edges |
| Light | 15 | Shadow detail, contrast, colour, depth of field |
| Setting | 10 | Ground, stone, plants, hills, sky |

The total is the weighted mean.
