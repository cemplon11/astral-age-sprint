# ASTRAL AGE — Pilot: The Seventh Moon

A 48-second vertical pilot for an original 80s New Age space-magic fantasy
series, made for the make.fun bounty "Astral Age Sprint: One Minute of Star
Magic".

Lyra, Keeper of the Seventh Moon, and her winged orb companion Pip follow the
silence of the stars: a crystal temple portal, a ride on the skywhale, the
return of the Eclipse Priest, one great spell, and the falls of Aurora.

Everything is original to this entry — characters, worlds, and the
synthesised New Age pad-and-bell soundtrack.

## Files

- `video.mp4` — the pilot: 1080×1920, 48 s, H.264 + AAC.
- `keyframes.jpg` — the sheet of 8 stills, made from `video.mp4` with the
  exact ffmpeg commands in the bounty rules.
- `make_video.py` — the program that made the video (Pillow + numpy + ffmpeg).
  Run `python3 make_video.py` to re-render `video.mp4`.
- `main.py` — copies `keyframes.jpg` to `/output/entry.png` and prints the path.
