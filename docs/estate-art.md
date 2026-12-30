# Frontera art references

Lloyd and Javier use the two supplied model references. [Lloyd and Javier in the comic](https://thedailyfandom.org/lloyd-frontera-greatest-estate-developer-2021/) and the [cast gallery](https://manhwarium.com/en/work/the-greatest-estate-developer) are supplemental visual references. These are third-party pages. Their images are not bundled.

| Character | Reference |
| --- | --- |
| Javier Asrahan | [Character card](https://manhwarium.com/en/card/tged-javier-asrahan) |
| Ppodong | [Character card](https://manhwarium.com/en/card/tged-ppodong) |
| Baron Arcos Frontera | [Character card](https://manhwarium.com/en/card/tged-arcos-frontera) |
| Bangul | [Character card](https://manhwarium.com/en/card/tged-bangul) |
| Arosh | [Character card](https://manhwarium.com/en/card/tged-arosh) |
| Tordes | [Character card](https://manhwarium.com/en/card/tged-tordes) |
| Hamang | [Character card](https://manhwarium.com/en/card/tged-hamang) |
| Chief Akush | [Character card](https://manhwarium.com/en/card/tged-akush) |
| Baroness Marbella Frontera | [Character card](https://manhwarium.com/en/card/tged-marbella-frontera) |
| Sir Neumann | [Character card](https://manhwarium.com/en/card/tged-neumann) |
| Suho Kim | [Character card](https://manhwarium.com/en/card/tged-kim-suho) |
| Lupellan | [Character card](https://manhwarium.com/en/card/tged-lupellan) |
| Viscount Lakona | [Character card](https://manhwarium.com/en/card/tged-viscount-lakona) |
| Shiloh | [Character card](https://manhwarium.com/en/card/tged-shiloh) |

The gallery uses different spellings from the novel. Lakona appears to correspond to Lacona. Lupellan and Shiloh are potential matches for Ruperlan and Shylo and need confirmation. No verified individual reference was found for Sir Ulrich, Mitrosh, the publican or his wife. The creditor and foreman use original role designs.

## Asset notes

The animal and wildflower meshes, three nature sounds, animal movement and painted shader techniques come from the local Peat and Parcel project. The estate uses its own habitat placement, terrain heights, navigation, water level, palette and daylight clock.

The rigged mesh pass in `scripts/estate-sculpt.mjs` takes an original export directory as its argument. The four original GLBs are in the citizens directory at commit `3745a63`. Run from the repository root. The script refuses a second pass over a finished mesh.

Run `godot --path godot --fixed-fps 60 res://tools/paint_review.tscn` for a rendered check of the manor, lake, wildlife counts and flight response.
