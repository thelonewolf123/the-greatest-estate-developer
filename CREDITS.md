# Credits

## 3D models
- Nature (trees, rocks, flowers, grass): **Stylized Nature MegaKit** by Quaternius — CC0. https://quaternius.com
- Mossback (`Dino`), Thornwolf (`Wolf`), Hollow Stone Warden (`Giant`), Lyra (`Adventurer`) by Quaternius — CC0, via https://poly.pizza
- Elder Bram: **"Animated Wizard" by Quaternius**, licensed under CC-BY 3.0 (https://creativecommons.org/licenses/by/3.0/), via https://poly.pizza/m/kttbFvCl2C

## Audio
- Sound effects and ambience are synthesized in code (`src/audio.js`).
- Voice acting generated with text-to-speech (Gemini TTS via OpenRouter) using `scripts/gen-voices.mjs`.

## Textures
- Water normals: three.js examples (MIT).

## Frontera, its rooms and the places of the novel

The buildings, interiors, goods, plants, building sites, ground, sky and every material on them
(`godot/assets/models/estate`, `models/later`, `models/plants`, `textures/estate`, `textures/plants`)
were made for this game by the scripts in `godot/asset-src/realism`. Nothing in them was downloaded.

## Village buildings and props (public/models/village)

All by **Quaternius**, licensed **CC0 1.0**, downloaded from Poly Pizza (poly.pizza):
Fantasy House (x3: house_a, house_b, house_stone), Fantasy Inn, Blacksmith, Fantasy Stable,
Bell Tower, Fantasy Sawmill, Market Stalls, Market Stand, Cart, Fence, Bonfire, Barrel, Crate, Torch.

## People and creatures (godot/assets/people, built by godot/asset-src/people)
- Base body, its shape targets and the weights for the skeleton: **MakeHuman** (makehumancommunity.org), CC0 1.0, from
  github.com/makehumancommunity/mpfb2 (`LICENSE.ASSETS`).
- Photographed skins, eyes, lashes and teeth: MakeHuman's system assets, CC0 1.0 as the makers list them today
  (static.makehumancommunity.org/assets/assetpacks/makehuman_system_assets.html). The copies used here come from Ubuntu's
  `makehuman-data` 1.1.1 package, whose own notice from 2015 gave them under the AGPL.
- Movement: "The data used in this project was obtained from mocap.cs.cmu.edu. The database was created with funding from
  NSF EIA-0196217." CMU says: "This data is free for use in research and commercial projects worldwide." Converted by B. Hahne
  and hosted at github.com/una-dinosauria/cmu-mocap. Which clip comes from which recording: godot/asset-src/people/motion.md.
- Hair, beards, clothes, armour, cloth patterns, tools, all creatures, the keyed clips and every character's design: made for this game.
