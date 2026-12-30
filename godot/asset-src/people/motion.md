# Motion

`assets/people/motion.glb` is built by `motion.py`: one skeleton (`rig.rest()`, mean man, hips at 0.939 m), 58 clips,
no mesh. 30 fps, rotations for every bone but root and eyes, a position track for `hips` only. Characters face +Z.

| clip | seconds | | speed at 1.0 | from |
|---|---|---|---|---|
| Idle | 6.03 | loop |  | CMU 77_02 (standing) |
| Idle_2 | 4.63 | loop |  | CMU 137_41 (strong man, waiting), hand on hip |
| IdleOld | 7.00 | loop |  | CMU 137_32 (old man, waiting) eased by half, right hand on a stick keyed |
| Listen | 6.17 | loop |  | CMU 77_02 mirrored, weight on one leg, nods keyed |
| IdleFolded | 6.03 | loop |  | CMU 77_02 mirrored, hands folded in front keyed |
| IdleCrossed | 4.63 | loop |  | CMU 137_41 (strong man, waiting), arms crossed keyed |
| IdleHilt | 6.03 | loop |  | CMU 77_02, left hand resting on a sword's pommel keyed |
| IdleBehind | 6.10 | loop |  | CMU 77_02, hands clasped behind the back keyed |
| IdleBrute | 4.63 | loop |  | CMU 137_41 (strong man, waiting), stooped, arms hung wide keyed |
| Walk | 1.03 | loop | 1.41 m/s | CMU 35_01 (walk) |
| WalkF | 1.10 | loop | 1.26 m/s | CMU 113_25 (walk, a woman) |
| WalkProud | 0.93 | loop | 1.28 m/s | CMU 82_09 (confident walk), head levelled, chest up |
| WalkOld | 0.80 | loop | 0.62 m/s | CMU 142_07 (elderly man), stoop eased |
| Run | 0.70 | loop | 4.17 m/s | CMU 35_22 (run/jog) |
| Sprint | 0.53 | loop | 5.83 m/s | CMU 127_06 (run), stride lengthened by 15% |
| Carry | 5.00 | loop |  | CMU 77_02, arms keyed round a crate |
| CarryWalk | 1.13 | loop | 1.11 m/s | CMU 113_26 (walk and carry), arms keyed round a crate |
| Work | 2.37 | loop |  | CMU 79_04 (digging), hands moved apart on one shaft, blade brought down to the ground |
| Hammer | 1.60 | loop |  | CMU 62_08 (hammering a nail) for the body, the swing keyed |
| Saw | 1.73 | loop |  | CMU 62_03 (hand saw) |
| Sweep | 2.30 | loop |  | CMU 79_55 (sweeping), broom kept on the floor |
| Talk | 5.63 | loop |  | CMU 19_08 (conversation, explaining with the hands), eased by a third |
| Talk_2 | 9.40 | loop |  | CMU 19_08 (conversation, explaining with the hands), the big gestures |
| Talk_3 | 5.70 | loop |  | CMU 19_10 (quarrel, angry hand gestures) |
| Eat | 6.90 | loop |  | CMU 80_33 (eating soup) |
| Drink | 5.00 | loop |  | CMU 13_09 (drinking soda) |
| Sit | 7.00 | loop |  | CMU 14_31 (sitting on a stepstool) held, small movements of 77_02 added |
| SitTalk | 6.20 | loop |  | CMU 19_08 from the waist up on the seat of 14_31 |
| Sleep | 8.00 | loop |  | keyed: on the back, one hand on the belly, breathing |
| WakeUp | 3.20 | once |  | keyed on the lying pose: jolts awake, sits up on both hands, stares about |
| StandUp | 1.37 | once |  | CMU 14_31 (standing up from a stepstool), start seated as in Sit, end as in Idle |
| Kneel | 5.00 | loop |  | keyed: one knee down, head bowed; small movements of 77_02 added |
| Cower | 4.93 | loop |  | keyed on 77_02: crouched, arms over the head, trembling |
| PushUp | 1.60 | loop |  | keyed |
| Guard | 6.03 | loop |  | CMU 77_02, chin up, both hands stacked on a pommel keyed |
| Cheer | 3.83 | loop |  | CMU 79_69 (very happy) |
| Dance | 1.37 | loop |  | CMU 141_12 (dance, the twist) |
| Wave | 2.20 | once |  | CMU 113_27 (wave), hand raised |
| Bow | 3.00 | once |  | CMU 113_02 (bow), right hand brought to the heart |
| Nod | 1.30 | once |  | CMU 77_02, nod keyed |
| ShakeHead | 1.70 | once |  | CMU 77_02, shake keyed |
| Laugh | 3.20 | once |  | CMU 79_70 (laughing) |
| Shock | 2.00 | once |  | keyed on 77_02: recoils a step, hands up |
| Facepalm | 2.60 | once |  | keyed on 77_02 |
| Point | 1.90 | once |  | keyed on 77_02 |
| Shrug | 1.70 | once |  | keyed on 77_02 |
| Think | 4.00 | once |  | keyed on 77_02: hand on chin, the other arm under the elbow |
| Clap | 2.40 | once |  | keyed on 77_02 |
| PickUp | 1.83 | once |  | CMU 137_27 (normal pick up) |
| Give | 2.20 | once |  | keyed on 77_02 |
| LookHands | 4.20 | once |  | keyed on 77_02: stares at both hands, turns them over, flexes the fingers |
| TouchFace | 3.20 | once |  | keyed on 77_02: feels his own cheeks and jaw |
| Salute | 2.00 | once |  | keyed on 77_02: fist to the heart |
| HitReact | 0.80 | once |  | keyed on 77_02: struck from the front right |
| Attack | 0.83 | once |  | CMU 02_09 (swordplay), retimed: draws back and cuts across |
| ShovelStrike | 0.67 | once |  | keyed on 77_02: two-handed chop from over the left shoulder, contact at 0.293 s (44%) |
| Jump | 1.10 | once |  | CMU 118_01 (jump), retimed; the rise itself is left to the game: at the top the feet hang at ground height |
| Death | 2.00 | once |  | CMU 90_18 (rug-pull fall): buckles, falls on the back and stays down |

## Using it

- **Other heights.** Set `Skeleton3D.motion_scale = hips_rest_y / 0.939` for each person, then feet meet the ground and gait
  speeds scale by the same ratio (a woman with hips at 0.78 walks WalkF at 1.26 x 0.83 = 1.05 m/s). To stop feet sliding play a gait at
  `ground speed / (clip speed x ratio)`.
- **Track paths** read `Motion/Skeleton3D:bone`; the part before the colon has to become the path to the person's own skeleton.
- **Import.** Every track is keyed off the rest pose on purpose, so importers that drop unchanged tracks keep all 52. Loops are not
  flagged in the file; the table says which ones to set.
- **Held things.** A shaft runs along the hand's X axis through (0, 0.095, -0.047) in the hand's own frame.
  The thumb's side is -X on `hand_R` and +X on `hand_L`.
  - Work, ShovelStrike: the shaft goes from the right fist (butt) to the left fist and on to the blade. The blade's tip is meant to be
    1.38 m from the right fist; it enters the ground 1.2-1.3 m ahead in Work. The left hand
    slides, 0.53 to 0.82 m from the right one, because arms do not reach 0.9 m apart at every moment of a throw.
  - ShovelStrike: contact at 0.293 s, 44% of the clip, straight ahead at waist height.
  - Sweep: same line, broom end 1.42 m from the right fist, on the floor. Here the right thumb points up the shaft.
  - Hammer, Attack: tool in the right hand, head or blade towards the thumb (-X). Hammer hits at 0.0 and 0.8 s.
  - Carry, CarryWalk: a crate 0.38 m wide, its middle at about (0, 1.1, 0.4). IdleOld: a stick under (-0.27, 0.84, 0.41). Guard: a pommel at
    (0, 1.04, 0.37). Eat: bowl in the left palm, spoon in the right hand. Drink: cup in the right hand.
- **Where the body is.** Standing clips and gaits: hips over the origin. Sit, SitTalk: hips over the origin at 0.545 (stool of 0.45 m), feet 0.35 m ahead.
  StandUp starts there and ends standing 0.37 m ahead of the origin, so move the body by that much when it ends.
  Sleep: feet at the origin, hips at z -0.90, head at z -1.6, as in the old clip; WakeUp starts in that pose and ends sitting there.
  Death falls backwards; feet end 0.9 m ahead, the hips over the origin, the head at z -0.6. Jump keeps the feet at ground height: the game lifts the body.
  Shock ends one short step back with the hands still up; every other one-shot but Attack, ShovelStrike, Death, WakeUp and LookHands ends in Idle's stance.

## Sources

CMU Graphics Lab Motion Capture Database, BVH conversion by B. Hahne, github.com/una-dinosauria/cmu-mocap (`READMEFIRST.txt`):

> CMU places no restrictions on the use of the original dataset, and I (Bruce) place no additional restrictions on the use of this
> particular BVH conversion. Here's the relevant paragraph from mocap.cs.cmu.edu: "Use this data! This data is free for use in research
> and commercial projects worldwide. If you publish results obtained using this data, we would appreciate it if you would send the citation
> to your published paper to jkh+mocap@cs.cmu.edu, and also would add this text to your acknowledgments section: The data used in this
> project was obtained from mocap.cs.cmu.edu. The database was created with funding from NSF EIA-0196217."

Trials used: 02_09, 13_09, 14_31, 19_08, 19_10, 35_01, 35_22, 62_03, 62_08, 77_02, 79_04, 79_55, 79_69, 79_70, 80_33, 82_09, 90_18, 113_02, 113_25, 113_26, 113_27, 118_01, 127_06, 137_27, 137_32, 137_41, 141_12, 142_07.
Rebuild: check those out (`data/035/35_01.bvh` and so on), then `CMU=.../cmu-mocap/data /opt/bpyenv/bin/python motion.py`.

Captured knees are 15 to 20 degrees too bent and have no fingers: `motion.py` raises the hips, pins and flattens the feet, and poses the hands.
