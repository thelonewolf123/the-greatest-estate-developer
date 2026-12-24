# Frontera animation checks

Godot 4.8 loaded all three animated character assets. All 25 imported clips passed individual playback checks. Each clip ran from its first pose to the end at 60 samples per second. Every bone transform had to remain finite, and more than a third of samples had to differ from the opening pose. These checks detect missing or frozen animations. They cannot judge every contact, foot slide or clothing intersection.

## Samples that differed from the opening pose

| Clip | Lloyd | Javier | Estate worker |
| --- | ---: | ---: | ---: |
| Death | 90/90 | 90/90 | 90/90 |
| Eat | 99/100 | 99/100 | 99/100 |
| Idle | 149/150 | 149/150 | 149/150 |
| Run | 44/45 | 44/45 | 44/45 |
| ShovelStrike | 41/41 | — | — |
| Sleep | 179/180 | 179/180 | 179/180 |
| Talk | 119/120 | 119/120 | 119/120 |
| Walk | 69/70 | 69/70 | 69/70 |
| Work | 80/81 | 80/81 | 80/81 |

## Gameplay checks

- Lloyd and Javier both passed reaction and blink tests. Ppodong, Bangul and the wild ant passed separate procedural motion tests.
- In a rendered window, the attack button triggered a windup, one damage event and a return to idle in each camera mode. Contact is timed to frame seven of the sixteen-frame Blender action.
- The quiet approach, survey tag, rear strike and ant collapse passed. Both exploration and combat players started with tracks longer than 47 seconds.
- The scripted campaign test verified all 24 routes and reached the season ending. It uses teleportation, supplies building materials and applies direct damage in the ant battle. The Newman encounter uses attack input.

## Captures

[First-person road](fps-idle.png) · [Shovel contact](fps-first-hit.png) · [Third-person windup](fps-third-lift.png) · [Ppodong](fps-ppodong.png)

## Repeat the checks

Run these from the repository root. The strike test writes screenshots to the Mac’s temporary directory.

```sh
godot --headless --path godot --fixed-fps 60 res://tools/test_motion.tscn
godot --headless --path godot --fixed-fps 60 res://tools/test_cast.tscn
godot --path godot --fixed-fps 60 --windowed --resolution 1152x648 res://tools/test_strike.tscn
godot --headless --path godot --fixed-fps 60 res://tools/test_story.tscn
```
