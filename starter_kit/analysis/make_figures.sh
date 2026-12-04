#!/bin/sh
# кадры для report.md, запускать из starter_kit
V=results/development/demo.mp4
python -m analysis.extract_frames --video $V --frames 101 102 103 104 --crop 140 110 320 250 --out ../report_assets/dev_jitter_t3.png
python -m analysis.extract_frames --video $V --frames 130 131 132 133 --crop 270 140 420 260 --scale 1.8 --out ../report_assets/dev_swap_132.png
python -m analysis.extract_frames --video $V --frames 140 141 142 143 --crop 270 120 430 260 --scale 1.6 --out ../report_assets/dev_lost_exit.png
cp results/gaps/gap_error.png ../report_assets/
