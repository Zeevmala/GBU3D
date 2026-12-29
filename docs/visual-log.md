# Visual log

Scores are 0 to 10 on the rubric in [visual-plan.md](visual-plan.md); the benchmark film still sits at 9 to 10.
From round 1, judges are new each time and see old and new frames in shuffled pairs, without being told which is which.
Judges drift by a few tenths between rounds, so trust the change within a round more than the absolute number.

| Round | Skin | Eyes | Hair | Head form | Costume | Light | Setting | Weighted |
|---|---|---|---|---|---|---|---|---|
| 0, baseline | 3.6 | 3.0 | 2.6 | 4.0 | 2.6 | 4.8 | 4.7 | 3.5 |
| 1 | 5.4 | 4.5 | 3.5 | 5.4 | 4.2 | 5.7 | 5.6 | 4.9 |
| 2 | 5.7 | 5.6 | 5.5 | 5.6 | 4.4 | 5.9 | 5.6 | 5.5 |

| 2, re-scored by the round 4 judges | 5.6 | 5.1 | 4.8 | 5.6 | 4.4 | 5.7 | 5.5 | 5.3 |
| 4 | 5.6 | 5.2 | 5.2 | 5.6 | 4.5 | 5.7 | 5.5 | 5.4 |

Round 1 is scored here by the round 2 judges, so the two rows compare directly.

## Round 1
Subdivided heads, sculpted head maps, light scatter in skin, drawn eyes, strand hair, new hats.
Blind result: 5 of 6 frames won. Lost the wide shot: the men looked bald.

## Round 2
Fixed the bald figures: strand count was taken from the window size, not the size of the picture being exported, so a 4K still saved from a small window lost its hair too.
Denser and finer hair and beards, catchlights, lashes along the lid, coat skirt hung from the hem, shirt tucked under the neckerchief, shrubs down to the ground.
Blind result: 6 of 6 frames won.

## Round 3
Short hair cap, sideburn broken up, sharper close-up shadows, hat fixes. Blind result: a tie at best (one judge preferred round 2 throughout, the other split 2 to 2). Not kept as a whole.

## Round 4
Kept from round 3 the ear and sideburn repair, the sharper shadows and the smoother hats; put back the longer hair and clear iris. Less orange beard, single catchlight.
Blind result against round 2: 6 of 6 frames won, by small margins (about 0.1 weighted).

## Where it stands
Rounds 3 and 4 both gained less than 0.3, so the loop stops here by its own rule. Hand-tuning procedural shaders on MakeHuman bodies tops out near 5.5.
What is left needs different source material, not more tuning: clothing modelled with real thickness and seams, photographed (scanned) skin, and hair combed by an artist or a proper grooming tool.

## Live phase, steps 1 and 2: measuring and a steady picture
The target is now the live picture in the browser (see Benchmark in `visual-plan.md`). Earlier grades were given to saved stills and do not describe live frames, so live frames still need their first blind grading.

Live frames are now blended over time, following the camera and the figure in shot. Hair is stored as points in a texture and drawn in bundles. Hair too fine for the shadow map and figures outside the shot are no longer drawn.

Motion test at 640x360: RMS difference from a supersampled reference, in 8-bit steps, before and after. The after run warmed up 8 frames longer, so the moments differ slightly.

| Shot | Error before | after | Shimmer before | after |
|---|---|---|---|---|
| Sheriff | 3.10 | 3.08 | 3.74 | 1.67 |
| Surveyor | 6.19 | 3.80 | 6.20 | 2.07 |
| Drifter | 4.81 | 2.90 | 4.46 | 1.51 |
| Hand | 1.94 | 2.78 | 1.94 | 1.13 |
| Eyes | 3.37 | 3.72 | 3.53 | 1.68 |
| Wide | 8.95 | 4.04 | 4.30 | 1.76 |
| Orbit | 9.11 | 7.76 | 12.40 | 9.67 |

The hand and eyes are slightly softer than before in exchange for the steadier picture. A fast orbit still shimmers most.

| Cost | Before | After |
|---|---|---|
| Triangles, heaviest close-up | 8.9 M | 3.85 M |
| Hair memory, desktop | 345 MB | 45 MB |
| Hair memory, phone | 121 MB | 16 MB |
| Single file | 45 MB | 37.4 MB |

Frame rate on real graphics hardware has not been measured yet.
