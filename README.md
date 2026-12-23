# STAR SWARM for the Videoton TV Computer

A fixed-shooter in the swarm-attack style for the Videoton TV-Computer (TVC),
written in Z80 assembly. It runs on the 32K and 64K models.

![Title screen](galaxian_title.png)

- 10×6 alien formation, divers from the edges, twinkling stars, explosions
  with noise
- two-voice title music with envelopes and noise drums
- generated in-game music that follows the action, with a cadence at the end
  of each wave
- commanders dive with escorts: shoot the escorts first for up to 800
- a bonus ship now and then, worth 100 to 500 points
- keys: cursor keys, joystick or Y / X to move, Fire, Space or Shift to
  shoot, M toggles
  the music

## Building

Needs, in this folder:

- [sjasmplus](https://github.com/z00m128/sjasmplus) (`sjasmplus.exe`)
- `TVCTape.exe` (included), which wraps the binary into a TVC `.cas` file
- Python 3, for `tools/mksprites.py` (it makes `gfx_data.a80` and
  `gfx_build.a80` from `art/sprites.txt`)

```powershell
.\build.ps1             # galaxian.cas
.\build.ps1 -AutoPlay   # the computer plays, for testing
.\build.ps1 -Timing     # border colours show drawing and logic time
```

Load `galaxian.cas` on a TVC or in an emulator. `PLAN.md` describes the
design, the memory layout and the sound system.
