# Asset credits

Everything in this folder is CC0 1.0 (public domain). Attribution is not required; it is given here so the sources can be traced.

| File | Source | Changes |
|---|---|---|
| `marshal.glb`, `surveyor.glb`, `drifter.glb` | MakeHuman base mesh, targets, skins and clothes, as packaged in the npm package `ara3d-data` | Shaped into three original characters, recoloured, re-rigged, packed into one atlas each |
| `*_head_c.webp`, `*_head_n.webp` | MakeHuman skins, same package | Repainted per character; wrinkles, pores and relief sculpted by `tools/bake/head.py` |
| `oak.glb`, `sprig.webp` | Poly Haven `island_tree_02` | Mesh reduced from about 1.07M to 7.5k triangles; leaves rendered to cards |
| `rock.glb`, `rock_*.webp` | Poly Haven `namaqualand_boulder_06` | Mesh reduced from 109k to 249 triangles, recoloured |
| `paving_*.webp` | Poly Haven `stone_pathway` | Resized, colour levelled |
| `ground_*.webp` | Poly Haven `dry_ground_rocks` | Resized, colour levelled |
| `scree_*.webp` | Poly Haven `rocks_ground_02` | Resized, colour levelled |
| `wall_*.webp` | Poly Haven `broken_wall` | Resized, colour levelled |
| `stone_*.webp` | Poly Haven `rock_boulder_dry` | Resized, colour levelled |
| `wood_*.webp` | Poly Haven `rough_wood` | Resized, colour levelled |
| `bark_*.webp` | Poly Haven `bark_brown_02` | Resized, colour levelled |

Poly Haven: https://polyhaven.com/license. MakeHuman assets: http://www.makehumancommunity.org/wiki/FAQ

Scripts that made these files are in `tools/bake/`. `tools/build.py` packs the page and this folder into one file.
