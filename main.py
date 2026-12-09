#!/usr/bin/env python3
"""Deliver the stills sheet for grading.

Copies keyframes.jpg (the 8-still sheet of video.mp4, made with the
competition kit's commands) to /output/entry.png and prints that path.
Standard library only.
"""
import os
import shutil


def main():
    root = os.path.dirname(os.path.abspath(__file__))
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    dest = os.path.join(out_dir, "entry.png")
    shutil.copyfile(os.path.join(root, "keyframes.jpg"), dest)
    print(dest)


if __name__ == "__main__":
    main()
