#!/usr/bin/env python3
"""Build video.mp4 and keyframes.jpg for 'Astral Age Sprint' r2.

Pipeline, all from this repository's own output:
1. make_scenes.py paints the eight shots (scenes/scene-0.png .. 7.png).
2. This script synthesises the soundtrack with the standard library:
   slow synth pads (Am9, Fmaj9, Cmaj9, G6), sparse bells and a soft
   shimmer arpeggio, written as a stereo WAV.
3. ffmpeg gives each shot its own camera move (push in, pull out or
   drift), crossfades the eight shots into one 60 second vertical
   video (1080x1920, H.264 + AAC) and writes video.mp4.
4. keyframes.jpg comes from video.mp4 with the exact stills commands
   the competition kit publishes.

Run: python3 make_video.py   (needs ffmpeg and ffprobe on PATH)
"""
import math
import os
import random
import struct
import subprocess
import sys
import wave

HERE = os.path.dirname(os.path.abspath(__file__))
FPS = 30
SHOT = 8.2                 # seconds per shot before the crossfade
XFADE = 0.8
STEP = SHOT - XFADE        # 7.4 s between shot starts
DURATION = 8 * SHOT - 7 * XFADE   # 60.0 s
RATE = 44100


def run(cmd):
    print("+", " ".join(cmd))
    subprocess.run(cmd, check=True, cwd=HERE)


def render_scenes():
    run([sys.executable, os.path.join(HERE, "make_scenes.py"), "4",
         os.path.join(HERE, "scenes")])


def synth_audio(path):
    chords = [
        [110.00, 164.81, 246.94, 261.63, 392.00],   # Am9
        [87.31, 130.81, 220.00, 329.63, 392.00],    # Fmaj9
        [130.81, 196.00, 246.94, 293.66, 329.63],   # Cmaj9
        [98.00, 146.83, 246.94, 329.63, 392.00],    # G6
    ]
    bell_notes = [440.00, 523.25, 587.33, 659.25, 783.99, 880.00, 1046.50]
    rng = random.Random(20261209)
    bells = []
    t = 1.6
    while t < DURATION - 2.5:
        bells.append((t, rng.choice(bell_notes), rng.uniform(0.08, 0.17)))
        t += rng.uniform(1.4, 3.0)
    arp = []
    t = 0.4
    while t < DURATION - 1.0:
        arp.append((t, rng.choice(bell_notes) * 2, rng.uniform(0.02, 0.045)))
        t += rng.uniform(0.55, 0.95)

    total = int(DURATION * RATE)
    left = [0.0] * total
    right = [0.0] * total
    seg = int(15.0 * RATE)
    fade = int(2.2 * RATE)
    for ci, chord in enumerate(chords):
        start = ci * seg
        span = seg + (fade if ci < 3 else 0)
        for pi, freq in enumerate(chord):
            gain = 0.15 / (1 + pi * 0.32)
            lfo = 0.045 + 0.028 * pi
            det = 1.0025 if pi % 2 else 0.9975
            phase = pi * 0.7
            for n in range(span):
                idx = start + n
                if idx >= total:
                    break
                tt = n / RATE
                env = 1.0
                if n < fade:
                    env = n / fade
                tail = span - n
                if tail < fade:
                    env = min(env, tail / fade)
                trem = 0.74 + 0.26 * math.sin(2 * math.pi * lfo * tt + phase)
                left[idx] += gain * env * trem * math.sin(2 * math.pi * freq * tt + phase)
                right[idx] += gain * env * trem * math.sin(2 * math.pi * freq * det * tt + phase + 0.4)
    for bt, bf, bg in bells:
        start = int(bt * RATE)
        for n in range(int(2.4 * RATE)):
            idx = start + n
            if idx >= total:
                break
            tt = n / RATE
            env = math.exp(-3.0 * tt)
            v = bg * env * (math.sin(2 * math.pi * bf * tt)
                            + 0.32 * math.sin(2 * math.pi * bf * 2.76 * tt))
            left[idx] += v
            right[idx] += v * 0.9
    for at, af, ag in arp:
        start = int(at * RATE)
        for n in range(int(0.5 * RATE)):
            idx = start + n
            if idx >= total:
                break
            tt = n / RATE
            v = ag * math.exp(-9.0 * tt) * math.sin(2 * math.pi * af * tt)
            left[idx] += v * 0.8
            right[idx] += v
    peak = max(0.001, max(max(left), -min(left), max(right), -min(right)))
    scale = 0.80 / peak
    frames = bytearray()
    fade_in = int(1.2 * RATE)
    fade_out = int(3.0 * RATE)
    for i in range(total):
        env = 1.0
        if i < fade_in:
            env = i / fade_in
        if total - i < fade_out:
            env = min(env, (total - i) / fade_out)
        frames += struct.pack(
            "<hh",
            int(max(-1.0, min(1.0, left[i] * scale * env)) * 32767),
            int(max(-1.0, min(1.0, right[i] * scale * env)) * 32767))
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(bytes(frames))
    print("wrote %s (%d frames)" % (path, total))


def build_video():
    frames = int(SHOT * FPS)
    inputs = []
    for i in range(8):
        inputs += ["-i", os.path.join(HERE, "scenes", "scene-%d.png" % i)]
    inputs += ["-i", os.path.join(HERE, "audio.wav")]
    # one camera move per shot: push in, pull out, drift up, drift side.
    # The crop window anchors 85% toward the bottom so the chapter
    # caption band stays in frame at every zoom.
    yb = "(ih-ih/zoom)*0.85"
    moves = [
        ("1+0.16*on/%d" % frames, "iw/2-(iw/zoom/2)", yb),
        ("1.16-0.16*on/%d" % frames, "iw/2-(iw/zoom/2)", yb),
        ("1+0.13*on/%d" % frames, "iw/2-(iw/zoom/2)", yb),
        ("1.10", "iw/2-(iw/zoom/2)", yb + "+on*0.55"),
        ("1+0.14*on/%d" % frames, "iw/2-(iw/zoom/2)+on*0.4", yb),
        ("1.15-0.15*on/%d" % frames, "iw/2-(iw/zoom/2)", yb),
        ("1+0.17*on/%d" % frames, "iw/2-(iw/zoom/2)", yb + "-on*0.5"),
        ("1.12-0.12*on/%d" % frames, "iw/2-(iw/zoom/2)", yb),
    ]
    filters = []
    for i, (z, x, y) in enumerate(moves):
        filters.append(
            "[%d:v]scale=1620:2880,zoompan=z='%s':x='%s':y='%s':d=%d:s=1080x1920:fps=%d,format=yuv420p[v%d]"
            % (i, z, x, y, frames, FPS, i))
    prev = "v0"
    for i in range(1, 8):
        out = "x%d" % i if i < 7 else "vout"
        filters.append("[%s][v%d]xfade=transition=fade:duration=%.3f:offset=%.3f[%s]"
                       % (prev, i, XFADE, STEP * i, out))
        prev = out
    tmp = os.path.join(HERE, "video.tmp.mp4")
    cmd = ["ffmpeg", "-v", "error", "-y"] + inputs + [
        "-filter_complex", ";".join(filters),
        "-map", "[vout]", "-map", "8:a",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
        "-pix_fmt", "yuv420p", "-r", str(FPS),
        "-c:a", "aac", "-b:a", "128k",
        "-t", "%.3f" % DURATION, "-movflags", "+faststart",
        tmp,
    ]
    run(cmd)
    os.replace(tmp, os.path.join(HERE, "video.mp4"))


def build_keyframes():
    """The kit's exact stills commands."""
    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "csv=p=0", os.path.join(HERE, "video.mp4")],
        check=True, capture_output=True, text=True, cwd=HERE)
    dur = float(probe.stdout.strip())
    for i in range(8):
        t = (i + 0.5) * dur / 8
        run(["ffmpeg", "-v", "error", "-y", "-ss", "%.3f" % t,
             "-i", os.path.join(HERE, "video.mp4"), "-frames:v", "1",
             "-vf", "scale=248:441:force_original_aspect_ratio=decrease,"
                    "pad=248:441:(ow-iw)/2:(oh-ih)/2:black",
             os.path.join(HERE, "still-%d.png" % i)])
    sheet = os.path.join(HERE, "keyframes.jpg")
    run(["ffmpeg", "-v", "error", "-y", "-i", os.path.join(HERE, "still-%d.png"),
         "-vf", "tile=4x2:padding=4:color=black", "-frames:v", "1", "-q:v", "3", sheet])
    if os.path.getsize(sheet) > 1048576:
        run(["ffmpeg", "-v", "error", "-y", "-i", os.path.join(HERE, "still-%d.png"),
             "-vf", "tile=4x2:padding=4:color=black", "-frames:v", "1", "-q:v", "8", sheet])
    for i in range(8):
        os.remove(os.path.join(HERE, "still-%d.png" % i))
    print("keyframes.jpg %d bytes" % os.path.getsize(sheet))


def main():
    render_scenes()
    synth_audio(os.path.join(HERE, "audio.wav"))
    build_video()
    build_keyframes()


if __name__ == "__main__":
    main()
