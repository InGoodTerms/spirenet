# Project overview
Owner: Tyler. Independent fork of YuuLuo/spirenet: https://github.com/InGoodTerms/spirenet. Upstream MIT license; Mega Crit owns the game. This project uses a legitimately installed game with the original engine, and distributes no proprietary game files.

## Goals
- Maintain compatibility with new game versions independently.
- Train our own weights on consumer hardware, beginning with Ironclad.
- Aim for independently measured 90%+ A10 on every character (aspirational, not guaranteed).
- Improve training efficiency via controlled research once the foundation is strong.
- Eventually build contextual statistics and post-run coaching, using recorded public decisions and calibrated alternative suggestions; no hidden information.

## Scope now
Ordinary solo PPO, starting from the best own checkpoint, with gradual ascension curriculum. No live gameplay automation or coaching implementation now. Boss-practice research is shelved, not deleted. See ROADMAP.md and STATUS.md.

## Local environment
CachyOS Linux, fish shell, Ryzen 7 7800X3D, Radeon RX 9070 XT (16 GB), 32 GB RAM. ROCm-backed PyTorch uses the cuda device API; HIP_VISIBLE_DEVICES=0 isolates the discrete GPU. Verify these values on the machine when relevant.
