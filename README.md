# Fun Skills

<p align="left">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue.svg" alt="License: MIT"></a>
  <img src="https://img.shields.io/badge/python-3.10%2B-blue.svg" alt="Python 3.10+">
  <img src="https://img.shields.io/badge/skills-3-brightgreen.svg" alt="3 Skills">
  <img src="https://img.shields.io/badge/output-Pure%20SVG%20%26%20HTML-purple.svg" alt="Pure SVG/HTML">
</p>

> A collection of fun, self-contained AI agent skills — from **local-first Claude Code year-in-review recaps** to **generative SVG architectural interiors and hand-inked sketchnotes** backed by deterministic evals.

---

## Skills in This Collection

| Skill | What It Does | Entry Point |
|---|---|---|
| **Claude Code Crunched** | Local-only year-in-review of how you work with Claude Code (catchphrase, biggest day, the turn from orders to questions, top corrections, which saved rules worked) with share-safe 1080×1350 PNG cards. | [`skills/claude-code-crunched/SKILL.md`](skills/claude-code-crunched/SKILL.md) |
| **Spatial Architect** | Art-directed 2D/2.5D SVG architectural interior scenes with metric scale (`288px = 1m`), one-point perspective, and 31 deterministic physics/pixel evals. | [`skills/spatial-architect/SKILL.md`](skills/spatial-architect/SKILL.md) |
| **Doodle Architect** | Hand-inked sketchnotes and napkin diagrams in pure zero-JS SVG using motor kinematics, wrist bowing, watercolor washes, and AST validation. | [`skills/doodle-architect/SKILL.md`](skills/doodle-architect/SKILL.md) |

---

## Table of Contents

- [Skills in This Collection](#skills-in-this-collection)
- [1. Claude Code Crunched](#1-claude-code-crunched)
- [2. Spatial & Doodle Architects](#2-spatial--doodle-architects)
  - [Deterministic Evals > Vague Prompting](#deterministic-evals--vague-prompting)
  - [Showcase: Kyoto Kissaten (Spatial Architect)](#showcase-kyoto-kissaten-spatial-architect)
  - [Showcase: Kyoto Kissaten (Doodle Architect)](#showcase-kyoto-kissaten-doodle-architect)
- [How to Install & Use with Your AI Agent](#how-to-install--use-with-your-ai-agent)
- [Running the Deterministic Evaluation Suites](#running-the-deterministic-evaluation-suites)
- [Repository Structure](#repository-structure)
- [License](#license)

---

## 1. Claude Code Crunched

A year-in-review of how **you** work with Claude Code, built from your own local `~/.claude` logs. Not tokens and streaks: your catchphrase, your biggest day, the turn from giving orders to asking questions, your most common correction, and which of your saved rules actually worked.

- **8 chapters, one idea per screen:** Cold open, Where you lived, Biggest day, How you talk, The turn, Where it breaks, The rules you wrote (with a random-date placebo), and Your title + the one rule you haven't written yet.
- **Subagent labeling:** Dispatches parallel subagents (Haiku for intent, Sonnet for corrections and saved memories).
- **Share-safe cards:** Each slide has a **↓ save this card** button that downloads a 1080×1350 PNG stripped of verbatim prompt text and project names.
- **Local only:** Python 3.10+ stdlib only. Reads `~/.claude`, never reads tool results, and never uploads anything.

**Trigger in Claude Code:**
> *"crunch my Claude Code year"*

Full details and environment settings in [`skills/claude-code-crunched/README.md`](skills/claude-code-crunched/README.md).

---

## 2. Spatial & Doodle Architects

### Deterministic Evals > Vague Prompting

LLMs struggle with spatial reasoning, perspective foreshortening, and authentic motor kinematics when prompted naively. They generate floating clip-art, impossible lighting angles, and sterile geometric boxes.

**Spatial & Doodle Architects solve this by pairing generative skills with deterministic evaluation engines:**
1. **Mathematical Grounding**: Every scene begins with declared metric scales (`288px = 1m`), floor datum planes (`y = 720`), and standing camera heights ($H_{\text{cam}} = 1.65\text{m}$).
2. **Deterministic AST Evals**: The evaluation script parses the raw SVG DOM to enforce 31 non-negotiable physical laws (emitter-to-pool optics, span closures, contact shadows, collision prevention).
3. **Pixel-Tier Luminance Histograms**: Headless Chrome renders the output and verifies that shadows reach deep tones, highlights pop, and zero pure black (`#000000`) is used.
4. **Self-Improving Loops**: The agent runs the eval, receives structured programmatic error diffs, and corrects the SVG code until it reaches 0 errors.

We asked both skills to render the exact same real-world scene:
> *"Kyoto Kissaten: Gion district morning drip coffee counter with Shoji window looking out to bamboo, Hinoki bar slab, copper gooseneck kettle, triple brass V60 drip station, calligraphy menu slats, and shop cat."*

### Showcase: Kyoto Kissaten (Spatial Architect)

![Kyoto Kissaten Spatial Progression Grid](examples/spatial/01-kyoto-kissaten/kyoto-kissaten-progression-grid.png)

<details>
<summary>8-Shot Progression & Physics Eval Loop</summary>

| Shot | Visual State | What the Eval Pointed Out | How We Fixed It |
|---|---|---|---|
| **01** | <img src="examples/spatial/01-kyoto-kissaten/shots/shot-01-zero-shot.png" width="360" alt="Spatial Shot 01"> | **FAIL (3 errors):**<br>• `datum_declared`: Missing floor datum<br>• `scale_declared`: No metric scale<br>• `camera_height`: Ungrounded floating coordinates | Stated Stage 0 metric brief: declared `<!-- SCALE: 288px = 1m -->` and `<!-- DATUM y=720 -->` reference plane. |
| **02** | <img src="examples/spatial/01-kyoto-kissaten/shots/shot-02-envelope.png" width="360" alt="Spatial Shot 02"> | **FAIL (2 errors):**<br>• `room_declared`: Missing 3D room boundary<br>• `envelope_closes`: No foreshortened floor planks | Declared `<!-- ROOM: 5.00w x 6.00d x 3.12h -->`. Built Phase 1 envelope: plaster back wall (`y=0..720`), foreshortened hinoki floor (`y=720..900`), and cedar baseboard. |
| **03** | <img src="examples/spatial/01-kyoto-kissaten/shots/shot-03-apertures-fixtures.png" width="360" alt="Spatial Shot 03"> | **WARN:**<br>• `wall_collisions`: Fixtures colliding with aperture frame<br>• Missing garden depth cue | Ordered Phase 2 Apertures before Phase 3 Fixtures. Added shoji window frame with misty bamboo silhouettes and cedar menu slats. |
| **04** | <img src="examples/spatial/01-kyoto-kissaten/shots/shot-04-lighting-sunbeam.png" width="360" alt="Spatial Shot 04"> | **ERROR `pool_shape_mismatch`:**<br>• *Window aperture projected to a round ellipse pool instead of a quadrilateral.* | Replaced ellipse with Law F3 floor-projected quadrilateral polygon: `<polygon id="sun-pool" points="380,720 900,720 1020,900 260,900" />` aligned to 34° morning sunbeam. |
| **05** | <img src="examples/spatial/01-kyoto-kissaten/shots/shot-05-counter-joinery.png" width="360" alt="Spatial Shot 05"> | **ERROR `object_scale`:**<br>• *Counter height eyeballed rather than derived from metric scale.* | Derived exact 0.80m bar height ($230\text{px}$) from $288\text{px} = 1\text{m}$. Added `data-real="2.64x0.72"` to solid hinoki counter casework in Phase 5. |
| **06** | <img src="examples/spatial/01-kyoto-kissaten/shots/shot-06-coffee-props.png" width="360" alt="Spatial Shot 06"> | **WARN `density`:**<br>• Flat prop surfaces lacking Gibsonian physical affordances | Added Phase 6 artisanal pour-over gear: copper gooseneck kettle, triple brass V60 station, ceramic cones, amber bean jars, matcha chawan, and cup on saucer. |
| **07** | <img src="examples/spatial/01-kyoto-kissaten/shots/shot-07-occlusion-shadows.png" width="360" alt="Spatial Shot 07"> | **ERROR `no_pure_black` & `floor_contact`:**<br>• Pure `#000000` black shadows<br>• Missing contact occlusion at datum | Replaced black with warm indigo `#2c1d11` and cedar `#5c4033` contact shadows beneath counter slab, along baseboard, and under props at datum `y=720`. |
| **08** | <img src="examples/spatial/01-kyoto-kissaten/shots/shot-08-atmospheric-final.png" width="360" alt="Spatial Shot 08"> | **PASS (0 errors, 0 warnings):**<br>• Pixel-tier histogram verified<br>• All 31 physical rules satisfied | Grounded bentwood stools on datum `y=720` (`data-real="0.24x0.45"`), added curling steam wisps, and applied zero-JS GPU architectural paper grain shader. |

</details>

### Showcase: Kyoto Kissaten (Doodle Architect)

![Kyoto Kissaten Doodle Progression Grid](examples/doodle/01-kyoto-kissaten/kyoto-kissaten-doodle-grid.png)

<details>
<summary>8-Shot Progression & Kinematic Inking Loop</summary>

| Shot | Visual State | What the Eval Pointed Out | How We Fixed It |
|---|---|---|---|
| **01** | <img src="examples/doodle/01-kyoto-kissaten/shots/shot-01-zero-shot.png" width="360" alt="Doodle Shot 01"> | **FAIL (4 violations):**<br>• Rigid `<rect>` & `<line>` primitives<br>• Monotone `#000000` black strokes<br>• Zero motor kinematics or human hand variation | Rejected rigid primitives. Established freehand composition with organic coordinate spacing. |
| **02** | <img src="examples/doodle/01-kyoto-kissaten/shots/shot-02-layout.png" width="360" alt="Doodle Shot 02"> | **WARN:**<br>• Unbalanced focal hierarchy | Formulated the visual blueprint: Shoji window left, counter slab center, equipment band, and foreground stools. |
| **03** | <img src="examples/doodle/01-kyoto-kissaten/shots/shot-03-bowing.png" width="360" alt="Doodle Shot 03"> | **FAIL `motor_kinematics`:**<br>• Straight polygon segments | Applied Wood et al. quadratic Bézier wrist bowing (`Q` curves with $d/L \in [0.01, 0.04]$ chord normal deflection) and corner vertex overshoots. |
| **04** | <img src="examples/doodle/01-kyoto-kissaten/shots/shot-04-stroke-hierarchy.png" width="360" alt="Doodle Shot 04"> | **FAIL `stroke_hierarchy`:**<br>• Monotone stroke weights | Enforced 3-tier hierarchy: 4.0px hero contours (shoji/counter), 2.5px props, 1.2px fine interior wood grain and texture hatching. |
| **05** | <img src="examples/doodle/01-kyoto-kissaten/shots/shot-05-washes.png" width="360" alt="Doodle Shot 05"> | **FAIL `phases_ordered`:**<br>• Washes painted over ink strokes | Structured DOM into strict phases: Phase 2 watercolor washes rendered *underneath* ink lines with 3–5px deliberate misregistration. |
| **06** | <img src="examples/doodle/01-kyoto-kissaten/shots/shot-06-connectors-metaphors.png" width="360" alt="Doodle Shot 06"> | **WARN `storytelling_density`:**<br>• Missing atmospheric life | Added curling coffee steam wisps, falling drip droplets, Kanji calligraphy slats (珈琲, 深煎, 抹茶), and sleeping cat mascot. |
| **07** | <img src="examples/doodle/01-kyoto-kissaten/shots/shot-07-lettering-notes.png" width="360" alt="Doodle Shot 07"> | **WARN `typography_human`:**<br>• System sans-serif labels | Replaced with organic hand lettering, title banner with coral accent underline, and callout annotations. |
| **08** | <img src="examples/doodle/01-kyoto-kissaten/shots/shot-08-paper-texture-final.png" width="360" alt="Doodle Shot 08"> | **PASS (0 violations):**<br>• AST schema validated<br>• Archival paper shader rendered | Added zero-JS GPU archival cotton-rag paper texture and micro-scale stroke inking friction shader (`scale=0.8`). |

</details>

---

## How to Install & Use with Your AI Agent

### Google Antigravity & Gemini CLI

Clone this repository and symlink the skills you want into your agent skills folder:

```bash
git clone https://github.com/surendranb/fun-skills.git ~/skills/fun-skills

ln -s ~/skills/fun-skills/skills/claude-code-crunched ~/.gemini/antigravity/skills/claude-code-crunched
ln -s ~/skills/fun-skills/skills/spatial-architect ~/.gemini/antigravity/skills/spatial-architect
ln -s ~/skills/fun-skills/skills/doodle-architect ~/.gemini/antigravity/skills/doodle-architect
```

### Claude Code & Claude Desktop

Copy the skills into your project or personal `.claude/skills/` directory:

```bash
# Project-local
mkdir -p .claude/skills
cp -r ~/skills/fun-skills/skills/* .claude/skills/

# Or personal (~/.claude/skills)
mkdir -p ~/.claude/skills
cp -r ~/skills/fun-skills/skills/* ~/.claude/skills/
```

### Cursor, Windsurf, or Any LLM Harness

Point your coding assistant to the `SKILL.md` for the skill you want to run:
- [`skills/claude-code-crunched/SKILL.md`](skills/claude-code-crunched/SKILL.md)
- [`skills/spatial-architect/SKILL.md`](skills/spatial-architect/SKILL.md)
- [`skills/doodle-architect/SKILL.md`](skills/doodle-architect/SKILL.md)

**Prompting Examples:**
- *"Crunch my Claude Code year."*
- *"Using the Spatial Architect skill, generate a 1440x900 SVG interior scene for a 1970s Tokyo jazz kissa at 11:00 PM. Follow the 6-phase pipeline, declare datum at y=720, derive all casework from scale 288px=1m, and evaluate the scene with eval_scene.py."*

---

## Running the Deterministic Evaluation Suites

```bash
# 1. Evaluate Spatial SVG Scene (31 Physical AST & Pixel-Tier Checks)
python3 skills/spatial-architect/scripts/eval_scene.py examples/spatial/01-kyoto-kissaten/kyoto-kissaten.html --render

# 2. Run the 31-Rule Physics Test Suite
python3 skills/spatial-architect/scripts/test_rules.py

# 3. Evaluate Doodle SVG Sketchnote (Kinematic AST & Palette Compliance)
python3 skills/doodle-architect/scripts/eval_doodle.py examples/doodle/01-kyoto-kissaten/kyoto-kissaten-doodle.svg
```

---

## Repository Structure

```
fun-skills/
├── README.md
├── LICENSE
├── plugin.json
├── pyproject.toml
│
├── skills/
│   ├── claude-code-crunched/                # Local-first year-in-review for Claude Code
│   │   ├── README.md
│   │   ├── SKILL.md                         # 6-step pipeline: extract, label, analyze, render
│   │   ├── references/labeling.md           # Subagent labeling prompts
│   │   └── scripts/                         # extract, make_batches, check_labels, lenses, rules, story
│   │
│   ├── spatial-architect/                   # Realistic 2.5D interior scenes engine
│   │   ├── SKILL.md                         # 6-stage physical pipeline prompt
│   │   ├── references/                      # Mathematical laws (F1–F8, L1–L10) & rubric
│   │   └── scripts/                         # eval_scene.py + 31-rule test suite
│   │
│   └── doodle-architect/                    # Hand-inked sketchnotes engine
│       ├── SKILL.md                         # Motor kinematics & wrist bowing prompt
│       ├── references/                      # Kinematic formulas & watercolor shaders
│       └── scripts/                         # eval_doodle.py AST evaluator
│
└── examples/
    ├── spatial/
    │   └── 01-kyoto-kissaten/               # Master Spatial scene, 8 shots, grid & PDF
    │
    └── doodle/
        └── 01-kyoto-kissaten/               # Master Doodle scene, 8 shots, grid & PDF
```

---

## License

[MIT](LICENSE) © 2026 Surendran Balachandran
