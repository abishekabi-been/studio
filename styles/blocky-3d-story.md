# Master Style Sheet: blocky-3d-story

Calibrated directly against the `@JEXARIOO` Rotating Ring Town reference benchmark.

## 1. Identity & Pacing Contract
- **Format:** Vertical 9:16 (`1080x1920`, `30fps`), `42s–56s` runtime (strict QA window: `15s–59s`).
- **Tone:** First-person surreal worldbuilding mystery ("In this town, our entire civilization has been spinning...", "We had two extremely important rules...", "Wait... that's not a tower!"). Rapid `3.0s–5.0s` narrative beats progressing through 3 distinct visual acts.

## 2. Locked Visual DNA (Observed Reference Benchmarks)
- **Characters:**
  - Beveled blocky 3D characters (`make_blocky_character`) with articulated torso, arms, legs, backpacks, jackets/stripes, blocky hair caps, and **swappable 2D cartoon face expression textures** (`neutral`, `surprised`, `worried`, `determined`) generated via Pillow.
- **Environment & Mechanical Architecture:**
  - Concentric rotating circular town rings (`5` rings spinning in opposite directions) packed with vibrant low-poly pitched-roof houses (red, blue, yellow, teal, cream) + rounded low-poly trees + puffy clouds + surrounding mountain ridge.
  - Central towering dark obsidian monolith spire with golden ring emblem & engraved stone rule monument (`THE TWO RULES`).
  - Under-town chasm & secret tunnel system filled with giant interlocking toothed brass/wood gears, hanging warm lantern pools, dust motes, and volumetric light shafts.
  - Hidden control room with wood paneling, wall clocks, and glowing blue circular architectural blueprint table (`THE FIVE-RING LOCK` / `SEALED`).
- **3-Act Lighting Rig:**
  - **Act 1 (`act1_daylight`):** Cheerful saturated sky blue (`#4fa8ff`), crisp warm daylight key light, clean cast shadows.
  - **Act 2 (`act2_underground`):** Moody dark subterranean tunnels (`#110f14`), warm amber lantern point pools + subtle volumetric rim light.
  - **Act 3 (`act3_climax`):** Dramatic crimson-amber twilight sky (`#7c2d4a` → `#f97316`), broken-gear spark bursts, and massive glowing golden slit-pupil eye emerging between the stopped rings.

## 3. Captions & Audio
- **Lower-Third Captions:** Bold **single-word (or 1–2 word)** **yellow-to-white** captions (`#FFD60A` key/alternating beats + `#FFFFFF`) with thick dark stroke (`~3px`) & crisp drop shadow in the lower-third safe zone (`y ~76–82%`).
- **Audio:** Kokoro narration (`1.10x`) + mechanical gear/spark `thud`/`pop`/`whoosh`/`rise` SFX + subtle ducked ambient bed (`-14 LUFS`).
