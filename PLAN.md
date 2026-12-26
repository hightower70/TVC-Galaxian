# Galaxian for TVC — game logic

Status (2026-12-22): playable, with sound effects. 10 × 6 formation, firing, hits and explosions,
diving attackers with bullets, score / hi-score / lives / wave line, ship
death, game over, waves with rising difficulty.
The original graphics-only sources are in `backup/before-game-logic/`.

## Build and test

```
.\build.ps1             # normal game -> galaxian.cas
.\build.ps1 -AutoPlay   # the computer plays (tests without a joystick)
.\build.ps1 -Timing     # border colour: blue = drawing, red = logic
```
`build.ps1` runs `tools/mksprites.py` (art → `gfx_data.a80`), sjasmplus and
TVCTape. Edit sprites in `art/sprites.txt`, never `gfx_data.a80` /
`gfx_build.a80`.

### Memory (runs on the 32K TVC)
Everything lives in U0/U1 (`$19EF–$7FFF`), so the 32K and 64K machines run
the same program. The sprite data (`gfx_build.a80`, 4.7 KB, with the build
list on top) is needed only to make the compiled sprites. It is assembled
at the end of the program but for the top of U1 (`disp`, ending at `$8000`).
At the start `lddr` moves it there, and `SPRITE_BUILD_ALL` writes the
compiled code from `BUILD_AREA` (just above the stack) upwards, over the
space it left. Each sprite's code is longer than its data, so the code
comes nearest to unread data at the very end: the build checks that it ends
below `SPRITE_BUILD_LIST` (red border and stop if not). Now it ends at
about 0.5 KB below the list (check: `SPRITE_BUILD_LIST - BUILD_AREA - 12172`
from `galaxian.sym`; 12172 is the compiled code: per frame 9 + rows × width/2
× 4 + (rows-1) × 5 + 5 bytes). The blank explosion frames are loops
(`ERASE_FREE` / `ERASE_TIGHT` in `sprites.a80`), not compiled sprites: that
saved 1.5 KB, which made room for the bonus ship. The logo stores a row that repeats the row above only
once (`LOGO_ROWS`), which saved 1 KB for the music. The `assert` at `PROGRAM_END` only checks the loaded file.

YATE command line, e.g.
`yate run galaxian.cas --frames 3000 --profile --debug-info galaxian.lst`
(`--screenshot`, `--video` too). `yate debug galaxian.cas --monitor
--commands cmds.txt` gives breakpoints and watchpoints with conditions.
For interactive tests from Claude Code register the MCP server once:
`claude mcp add yate -- D:\Projects\Retro\YATE\YATE.Cli\bin\Release\net10.0\yate.exe mcp --folder D:\Projects\Retro\TVC\Galaxian --sjasmplus D:\Projects\Retro\TVC\Galaxian\sjasmplus.exe`

Measured (autoplay, 6000 frames, with the noise): the CPU waits for the next
frame ~51 % of the time, so the game runs at 50 frames/s with room to spare.
Frames lost: compare `FRAME_COUNT` (from `galaxian.sym`) in two states saved
200 frames apart (`--save-state x.tvcstate`, then `m <addr> <addr>` in the
monitor): it must grow by exactly 200.

## Controls
Joystick or cursor keys left/right (or Y / X, row 6 bits 6 and 2), fire, Space
or Shift (row 6 bit 3, either Shift). Fire starts a game.

## Screen
| Rows | Contents |
|---|---|
| 0–9 | score line: SCORE, HI, reserve ships, wave |
| 12–18 | bonus ship |
| 28–107 | formation, rows 14 px apart, columns 16 px apart |
| 150 | messages (PRESS FIRE, GET READY, GAME OVER) |
| 220–231 | ship |

Palette: black, blue, red, yellow.

## How it works

### Frame
Wait for `FRAME_COUNT` to change → drawing → logic. Interrupts stay on (the
noise samples); code that moves SP turns them off for short stretches only:
each compiled sprite (`CALL_SPRITE`), and the star loops, which let a waiting
interrupt in after every 8 stars (`STAR_IRQ_WINDOW`). Paging stays
U0, U1, video at `$8000`, system ROM at `$C000`.
Everything that writes the screen runs in the drawing phase in this order:
(clear play field when asked), one formation row (+ one repaired row),
explosions, divers, bonus ship, ship, texts, bullets erased, stars, bullets
drawn.
`MOVE_STARS` erases each star and draws it a row lower at once; a star is
erased only if its byte is still the one it wrote (so a sprite, text or logo
drawn over it keeps its pixels), and drawn only on black. The bullets are off
the screen while the stars move (`BULLETS_ERASE` / `BULLETS_PLOT`): a bullet
changes single pixels, so a star sharing a byte with one failed the check and
stayed on the screen, and more and more stars stopped moving. (Erasing all stars at the start of
the frame and drawing them at the end left them off the screen for ~90 scan
lines while the beam passed: no stars in the middle of the screen.)
Twinkling (`TWINKLE_STARS`, logic phase): about every second frame a random
star goes dark for 3–10 frames (up to 6 at once): its colour byte is set to
0, so `MOVE_STARS` draws and erases nothing, and put back later only if the
colour still fits the entry's pixel mask (the entry may hold a new star by
then; a colour outside the mask was never erased and left streaks).

### Sprites
Compiled sprites (`sprites.a80`), 4 pre-shifted copies each, built at start
from the generated data. Three kinds:
- **formation** (`FA_*`, `FE_*`): 4 bytes wide, no blank border. All aliens of
  a row share the pixel phase (16 px pitch), the row moves 2 px, and the byte
  column a row leaves behind is cleared explicitly.
- **free** (`DA_*`, `DE_*`): 6 bytes wide with a blank byte left/right and 2
  blank rows top/bottom, so a move of ≤ 4 px sideways / ≤ 2 px down erases
  its own trail. Divers and their explosions.
- **ship**: 6 bytes wide, blank byte on both sides.
- **bonus ship** (`BONUS`): like the ship (a frame may also name its
  phase in `SETS`, for a sprite that needs only some phases).
Aliens flap: phases 0–1 show frame A, phases 2–3 frame B.

### Formation (`formation.a80`)
60 slot states: empty, home, diving, explosion 1–3, erase. One row is drawn
per frame, so each alien moves 2 px every 6 frames. The march turns at the
edges of the occupied columns (`FORM_X` is mod 256, it may be "negative"
when the left columns are gone). A hit slot plays its explosion in place.

### Divers (`divers.a80`)
At most 2–4 at a time (by wave). A diver is a random alien at home in the
outermost column on one side (no alien at home or out on the outer side of
it); the side with room for the loop (54 px), either if both have it. So no
diver flies through the formation:
- LEAVE: out sideways and a bit up, turning down through `DIR_TABLE` (32
  directions, a step every 4 frames): ~45 px out, ~24 px down.
- DIVE: 1.75 px/frame down; it steers after the ship only below the
  formation (y ≥ 104). Fires at rows 100 and 140 (second shot from wave 2),
  EXIT at the bottom (erased there).
- RETURN: from the top, 40 px beside its slot down to its row, then
  sideways along the row into the slot.

Escort attack: when the diver is a commander (row 0), aliens of row 1
may go with it: the one under it, or if that slot is empty the one under
its inner neighbour; then the one under that escort (row 2), if the way out
is free. Never two side by side: their blank borders would clip each other.
They are divers with `D_LEADER` set and keep their offset from the
commander (14 rows apart: no overlap); they are moved after all others
(`DIVER_FOLLOW`). The commander's x range shrinks so its escorts stay on
the screen. An escort that leaves the bottom first is erased and waits
(`DS_HIDDEN`); when the commander comes back from the top they come back
together, and at home each goes on into its slot alone. If the commander is
shot the escorts take its course and fly on (`RELEASE_ESCORTS`). Commander
with escorts: 200 / 300 / 800 by escorts shot before it (the last two with
the bonus jingle). Only when the scheduler picks a commander and there is
room under `MAX_DIVERS_NOW`.

A free sprite's blank border (1 byte) still clips 2–4 px off a neighbour
alien when a diver starts or arrives. Each diver / explosion drawn over
formation rows marks them busy (`FORM_MARK_BUSY`); `FORMATION_DRAW` redraws
one such row a frame once nothing is over it (`FORMATION_REPAIR_ONE`).

### Bonus ship (`bonus.a80`)
There are no hardware sprites, so nothing may overlap it. After 12–32 s of
play it is due (`BS_WAIT`): no dive starts, and once every diver is home it
crosses the band above the formation (y 12, 1 px/frame, from a random side;
it can be shot only through a gap in the formation or past its end)
with a siren. Shot: 100/200/300/500 points (random), explosion, then the
points where it was hit for 1.2 s. No dive starts and the wave does not end
until it is gone; a lost ship waits for it too. The title's score table has
its row, and one for a commander with escorts.

### Bullets, collisions (`bullets.a80`)
Bullets are 4 px, yellow with a red pixel at the front (`PB_TIP`, `EB_TIP`), so
the direction shows: the player's at the top, the enemies' at the bottom.
`PLOT_VLINE` takes palette colours (bit 0 the high nibble; they were swapped
once, and the enemy bullets came out a dark blue).
One player bullet (6 px/frame), up to 4 enemy bullets (3 px/frame). Hits are
box / grid arithmetic, no pixel reads.

### Score (`hud.a80`)
BCD. Points in formation / diving: commander 60/150, guard 50/100, raider
40/80, drone 30/60; a commander with escorts 200/300/800. Extra ship at 7000. Texts are queued by the logic and
printed in the drawing phase.

### Title screen (`title.a80`)
Logo, score table (the four aliens flapping, points in the row / diving),
PRESS FIRE cycling yellow / red / blue, the extra ship line and the machine.
`ENTER_TITLE` → `TITLE_START` clears the play field; `TITLE_DRAW` (in place of
the game's drawing while the state is TITLE) draws the logo in 3 frames, the
texts in the 4th, then only the animation. Text colours: 1 red, 2 blue, 3
yellow (sprites: 1 blue, 2 red).

The logo is generated by `tools/mksprites.py` (`LOGO_TEXT`, own bold glyphs
in `LOGO_FONT`, slant, yellow / red with yellow top edges, blue shadow) into
`LOGO_ROWS` in `gfx_data.a80`; `python tools/mksprites.py --logo-preview
x.png` shows it. The title is "STAR SWARM", an original name (Galaxian is
Namco's).

### Game flow (`game.a80`)
TITLE → READY → PLAY → (DYING → READY | GAME OVER → TITLE);
PLAY → WAVE CLEAR → READY. After a lost ship the next one comes when all
divers are back. Difficulty per wave: dive interval 90 → 30 frames, more
divers at once, second shot.

### Sound (`sound.a80`)
One tone channel (ports `$04`/`$05` pitch and tone on, `$06` volume; the
graphics-mode bits of `$06` are kept). `SOUND_UPDATE` plays one frame of the
current effect. An effect is a list of `SND_STEP frames, volume, fade,
frequency, slide, jitter` steps: `fade` lowers the volume every n frames,
`slide` changes the pitch register every frame, `jitter` adds a random value
to it. `SND_NOISE frames, volume, fade, rows` plays noise instead: a random
sample every 2–6 character rows (hiss … rumble); the alien and ship
explosions use it. One effect at a time; a new one replaces it unless
the playing one is more important: dive 1 < fire 2 < alien hit 3 < wave
start / extra ship 4 < ship hit / game over 5 (in the code: drum 1, then
2..6). Dive and fire share the channel with the music, one frame each, while
a music voice sounds; the others take it while the music goes on silently
underneath; game over stops the music.
Keep pitch + jitter below 4096 (the register is 12 bits). Nothing writes the
tone ports directly: `TONE_SET` keeps pitch and volume and the next frame
interrupt puts them out, so every change comes at the same point of the frame.

### Music (`music.a80`)
Two voices and a drum list share the one channel. Each list is bytes: a
note (`M_C2` … `M_B6`), a rest, a new length (`MLEN frames`), an instrument
(`MINS`), jump, voice off, end. An instrument is a volume envelope and a
pitch envelope (one value a frame, `$80` holds, `$81 n` loops back): the
lead has a bright attack and vibrato, the bass a short pluck. The last frame
of each note is silent, so notes stay apart. While both voices sound they
take turns on the channel, one frame each (25 Hz); while one is silent the
other has it alone, which the short bass leaves to the lead most of the
time. A drum is a short effect (`SND_STEP` / `SND_NOISE` steps: kick is a
falling tone, snare, hi-hat and crash are noise) and takes the channel while
it plays. The title song (`SONG_TITLE`: intro, 8 bars over Am F G E Am F Dm
E, a fading close on A, 125 bpm, about 21 s) starts with the title screen
and loops until a game starts.

### Generated music (`musgen.a80`)
In the game the music is composed bar by bar: `COMPOSE_BAR` writes the next
bar of the three lists into small buffers at every bar line. A minor, 4-bar
phrases (start on Am, the B phrase on F/Dm/C; chords by a table of good next
chords; the phrase ends on E), 4 phrases a section in A A B A form: each
phrase reseeds its own xorshift generator, so the A phrases repeat exactly
and a new section brings new seeds. Notes are scale steps from the chord's
root (harmonic minor over E), so the bass, arpeggio and melody figures fit
every chord. The game's music is kept calm: its own softer instruments
(`INS_SOFT_*`) and drums (`D_SOFT_*`), so the effects stand out. Intensity
`GEN_LEVEL` 0..4 picks figures and layers; the tempo stays (16ths of 6 frames;
a single note may be at most 111 frames, so 16-step rests are written as two
8s): 0 half-note bass and a soft hat on 2 and 4, 1 quarter bass and kick,
2 eighth bass, kick and snare, 3 moving bass, arpeggios, fills, 4 + melody
and busy drums. `GEN_UPDATE` sets the target each frame
of the game from the aliens left (`FORM_OCCUPIED`, diving ones included):
60–46 → 0, 45–31 → 1, 30–16 → 2, 15–6 → 3, 5–0 → 4 (`GEN_LEFT_STEPS`), +1
from wave 3 or on the last ship (at most 4), 0 outside play (after a lost
ship too, so the music calms down and climbs back). The level moves a step
towards it only at bars 0 and 2 of a phrase, so every change lands on a
phrase (slower tempos and sudden drops sounded like the music was breaking
down). An earlier sum of divers out and recent kills changed too often: the
music only averaged it and hovered at 1–2; now each wave climbs 0 to 4. A cleared wave
ends the music at once with a cadence bar (`COMPOSE_CADENCE`: E for 40
frames with a snare roll, then A held and fading with a crash, 120 frames
in all; `WAVE_CLEAR_TIME` waits for it), then silent bars; the next wave
starts a new section at level 0. The M key turns
the music on and off (title: the MUSIC line; in play a short message).

### Interrupts (`irq.a80`)
The CRTC interrupt comes once a frame, at character row 17 (never re-armed):
`FRAME_COUNT`. While noise plays, it also starts the sound generator's timer
with the tone off: N interrupts per frame, one every k rows, each writing a
random 0 / volume to port `$06` (a 4-bit DAC with the tone off); the last one
stops the timer 3 rows before the next frame interrupt. The timer and the
CRTC share one request latch, so `TIMER_LEFT` says which one comes next.
(A first version re-armed the CRTC at every sample row, as Missile Command
does; late interrupts were missed and cost 1 frame in 15. With the timer a
late sample is only late.) Keep interrupts off for less than one sample
period (2 rows, 1600 cycles), or two samples merge and a frame is lost.

## Files
| File | Contents |
|---|---|
| `galaxian.a80` | start-up, main loop, frame order |
| `irq.a80` | interrupt: frame counter, tone output, noise samples |
| `formation.a80` | formation, march, row drawing |
| `divers.a80` | attacking aliens, dive scheduler |
| `bonus.a80` | the bonus ship |
| `player.a80` | controls, ship, autoplay |
| `bullets.a80` | bullets, hit tests, pixel line |
| `explosions.a80` | free explosions (divers, ship) |
| `hud.a80` | score, text printing, message queue |
| `game.a80` | state machine, waves |
| `title.a80` | title screen |
| `sound.a80` | sound effects |
| `music.a80` | two-voice music player, drums, the title song |
| `musgen.a80` | the game's generated music, intensity, the M key |
| `sprite_build.a80`, `gfx_build.a80` | start-up only: sprite builder and data (overwritten) |
| `starfield.a80`, `sprites.a80`, `tvcfunctions.a80`, `utils.a80` | as before (+ `SPRITE_BUILD_ALL`) |
| `art/sprites.txt`, `tools/mksprites.py` | art and its converter (also font, direction table) |

## Next
- A background formation hum (it would need the noise's timer, so only
  between effects).
- Flagship + escorts attack, more dive paths, colours per row with a raster
  palette split (Missile Command's `irq.a80`).
- When the formation has marched to the screen edge on the diver's side,
  the 40 px lane beside it is cut by the edge and a returning diver passes
  close to the outer column.
