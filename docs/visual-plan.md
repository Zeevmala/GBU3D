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
