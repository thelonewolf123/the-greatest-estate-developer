"""Perrin Loy's tune, "The Heir Goes Straight": an original 16-bar jig in D,
played by a small synthesised fiddle. Writes assets/audio/fiddle_stag.wav.
    python3 asset-src/open/fiddle_tune.py   (run from godot/)
"""
import math, random, struct, wave
RATE = 22050
random.seed(7)
N = {n: i for i, n in enumerate(["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"])}
def hz(note):
    return 440.0 * 2 ** ((N[note[:-1]] + 12 * (int(note[-1]) + 1) - 69) / 12)
# (note, eighths). Six eighths a bar.
A = "D4:2 F#4:1 A4:2 F#4:1 | G4:1 A4:1 B4:1 A4:3 | D5:2 C#5:1 B4:2 A4:1 | F#4:1 G4:1 E4:1 D4:3 | " \
    "D4:2 F#4:1 A4:2 B4:1 | C#5:1 D5:1 E5:1 D5:2 A4:1 | B4:1 A4:1 G4:1 F#4:2 E4:1 | D4:6 | "
B = "F#5:2 E5:1 D5:2 A4:1 | B4:1 C#5:1 D5:1 A4:3 | G4:2 B4:1 D5:2 B4:1 | A4:1 B4:1 G4:1 E4:3 | " \
    "F#5:1 E5:1 D5:1 C#5:2 A4:1 | B4:2 D5:1 A4:2 F#4:1 | G4:1 F#4:1 E4:1 C#4:2 E4:1 | D4:6"
tune = [t.split(":") for t in (A + B).replace("|", " ").split()]
EIGHTH = .205
total = sum(int(d) for _, d in tune) * EIGHTH + 1.2
buf = [0.0] * int(total * RATE)
t0 = 0.0
for k, (note, d) in enumerate(tune):
    dur = int(d) * EIGHTH
    f = hz(note)
    n = int((dur + .05) * RATE)
    start = int((t0 + random.uniform(-.006, .008)) * RATE)
    slide = random.choice([0, 0, .012])
    level = .23 * (1.12 if k % 3 == 0 else .92)
    ph = 0.0
    for i in range(n):
        t = i / RATE
        vib = .0055 * math.sin(2 * math.pi * 5.6 * t) * min(1, max(0, (t - .16) / .15))
        ph += f * (1 + vib - slide * math.exp(-t * 22)) / RATE
        env = min(1, t / .028) * min(1, max(0, (dur + .05 - t) / .06))
        s = sum(math.sin(2 * math.pi * ph * h) * a for h, a in ((1, .62), (2, .5), (3, .34), (4, .26), (5, .13), (6, .1), (7, .06)))
        scrape = random.uniform(-1, 1) * .05 * math.exp(-t * 26)
        j = start + i
        if 0 <= j < len(buf): buf[j] += (s * .5 + scrape) * env * level
    # An open string underneath on the long notes.
    if int(d) >= 3:
        for i in range(n):
            t = i / RATE
            j = start + i
            if 0 <= j < len(buf): buf[j] += .045 * math.sin(2 * math.pi * hz("D4") * t) * min(1, t / .05) * min(1, max(0, (dur + .05 - t) / .08))
    t0 += dur
# A low-ceilinged room.
for delay, gain in ((.031, .28), (.047, .2), (.083, .13)):
    k = int(delay * RATE)
    for i in range(len(buf) - 1, k, -1): buf[i] += buf[i - k] * gain
peak = max(abs(x) for x in buf)
with wave.open("assets/audio/fiddle_stag.wav", "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(RATE)
    w.writeframes(b"".join(struct.pack("<h", int(x / peak * 24000)) for x in buf))
print("%.1f s" % (len(buf) / RATE))
