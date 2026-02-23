# Procedural Planet/Terrain/Biome Generation Systems — Research Report

**Date:** February 23, 2026
**Researcher:** procgen-researcher (Claude Sonnet 4.6)

---

## Table of Contents

1. [No Man's Sky Generation Pipeline](#1-no-mans-sky-generation-pipeline)
2. [Terrain Generation Techniques](#2-terrain-generation-techniques)
3. [Biome Distribution Algorithms](#3-biome-distribution-algorithms)
4. [Procedural Flora and Fauna Generation](#4-procedural-flora-and-fauna-generation)
5. [Mineral and Resource Distribution](#5-mineral-and-resource-distribution)
6. [Open-Source Tools and Libraries](#6-open-source-tools-and-libraries)
7. [AI + Procedural Hybrid Approaches](#7-ai--procedural-hybrid-approaches)
8. [LLMs Driving Procedural Generation Parameters](#8-llms-driving-procedural-generation-parameters)
9. [Constraint Systems for Coherent Planets](#9-constraint-systems-for-coherent-planets)
10. [Existing AI + Procedural Planet Generation Projects](#10-existing-ai--procedural-planet-generation-projects)
11. [Key Research Papers (2024–2026)](#11-key-research-papers-20242026)
12. [Recommendations for This Project](#12-recommendations-for-this-project)
13. [Sources](#13-sources)

---

## 1. No Man's Sky Generation Pipeline

No Man's Sky (Hello Games) remains the most publicly discussed large-scale procedural planet generation system. It contains ~18.4 quintillion unique planets, all generated in real-time on modest hardware.

### Core Architecture

**Deterministic Seed System:**
- The entire universe is defined by a single master seed number fed into a deterministic engine.
- This guarantees that identical planets appear at identical locations for all players worldwide.
- Seed → local sub-seeds for each feature layer (terrain, creatures, flora, color, weather).

**GDC 2017 Talk — Continuous World Generation:**
- Presenter Innes McKendrick described the full pipeline: voxel-based world generation → polygonization → texturing → population → simulation.
- The engine is "agnostic" about content origin — it makes no distinction between generative content and hand-authored content, enabling artists and algorithms to work in the same pipeline.

### Planet Layer Pipeline

1. **Macro-scale**: Planetary type classification (lush, barren, toxic, frozen, radioactive, dead, exotic) driven by seed parameters.
2. **Terrain generation**: Voxel-based layered noise (not a simple heightmap — fully volumetric for caves and overhangs).
3. **Polygonization**: Marching Cubes or similar isosurface extraction from voxel data.
4. **Texturing**: Procedural texture blending based on height, slope, biome type. Artists provide multiple source textures per slot; the system blends them.
5. **Population**: Creatures, flora, and structures placed based on biome rules and density maps.
6. **Simulation**: Weather, creature behaviors, day/night cycles layered on top.

### Creature Generation

- **Blueprints/Descriptors**: Each body part (head, torso, legs, etc.) has a named descriptor. The system samples descriptors from pools and assembles valid combinations.
- **Superformula**: The Johan Gielis Superformula mathematically describes many biological shapes using a few adjustable parameters — used for organic shape variation.
- **L-Systems**: Lindenmayer systems drive plant and algae-like structures.
- **Validation**: A "valid critter" check ensures assembled creatures meet locomotion, anatomy, and aesthetic constraints before acceptance.

### Color and Texture

- Artists create multiple texture options per creature/environment part.
- Color palettes for the planet biome shift creature textures so they visually belong to the world.
- Deterministic but highly varied output means millions of visually distinct appearances.

### Key Insight

> "Our goal was to enable our artists to produce more, rather than replacing them with an algorithm." — Hello Games philosophy

---

## 2. Terrain Generation Techniques

### 2.1 Perlin Noise and Simplex Noise

**Perlin Noise:**
- Gradient noise creating smooth, natural-looking randomness. The classic terrain generation foundation.
- Artifacts appear along grid axes; less suitable for high-dimensional use.

**Simplex Noise (Ken Perlin, 2001):**
- Faster, fewer visual artifacts, better scaling to higher dimensions.
- Preferred for new terrain generation projects.

**Fractal Brownian Motion (fBm) / Octaves:**
- Stack multiple noise octaves at increasing frequencies with decreasing amplitudes.
- **Lacunarity** (~2.0): how much frequency multiplies each octave.
- **Gain/Persistence** (~0.5): how much amplitude decreases each octave.
- Typical starting point: lacunarity=2.0, gain=0.5, octaves=4–6.
- More octaves = more fine detail, higher cost.
- The Book of Shaders is the canonical resource for shader-based fBm implementation.

**Domain Warping:**
- Feed the output of one noise function back into the coordinates of another.
- Creates dramatically more complex, organic-looking terrain (caves, cliffs, alien formations).
- Highly effective for "alien" planet aesthetics.

### 2.2 Wave Function Collapse (WFC)

**Origin:** Based on quantum mechanics analogy for constraint propagation. Original implementation by Maxim Gumin.

**How It Works:**
1. Analyze an example tileset/image to extract adjacency rules.
2. Initialize all cells with all possible states (superposition).
3. Select the cell with lowest entropy (fewest valid states).
4. "Collapse" that cell to a random valid state.
5. Propagate constraints to neighbors, reducing their possible states.
6. Repeat until fully determined (or detect contradiction and backtrack).

**2024 Research Application:**
- A 2024 arxiv paper ([2412.04688](https://arxiv.org/abs/2412.04688)) adapted WFC for terrain heightmap generation using real-world Shuttle Radar Topography Mission (SRTM) elevation data as training examples. Results showed realistic terrain patterns using slope-based input + height-level transformations.

**Best Uses:**
- Tile-based biome transitions and region layouts.
- Dungeon/structure layouts within a biome.
- Less ideal for continuous heightmap terrain (use noise for that).

### 2.3 Hydraulic Erosion Simulation

**Purpose:** Post-process generated heightmaps to look geologically realistic — water carves valleys, transports sediment, deposits at deltas.

**Two Main Methods:**

**Cell-Based:**
- Terrain data stored in grid cells; each cell calculates water flow from neighbors.
- Simpler implementation, doesn't scale well to large maps.

**Particle-Based (preferred for games):**
- Spawn ~10,000+ particles (water droplets).
- Each particle moves downhill following gradient of the heightmap.
- Erodes terrain proportional to velocity and slope; deposits sediment when slowing.
- Fast, parallelizable, produces excellent results.

**GPU-Optimized Erosion (2024):**
- Modern GPU-accelerated erosion models are enabling real-time erosion simulation at scale.
- A 2024 Computer Graphics Forum paper introduced procedural erosion patterns for low-resolution terrain enhancement with spatial controllability.
- Large-Scale Terrain Authoring through Interactive Erosion Simulation (ACM TOG 2023) introduced artist-controllable erosion at massive scale.

**Key Insight:** Hydraulic erosion is the single most impactful post-process step for making procedural terrain look believable. Even simple particle erosion applied for ~50,000 iterations transforms "noisy" terrain into something geologically plausible.

### 2.4 Tectonic Plate Simulation (Voronoi-Based)

For planet-scale generation, simulated tectonics create macro-geography:

1. Pick N random tectonic plate seeds (typically 10–50).
2. Use Voronoi regions to assign terrain cells to nearest plate seed.
3. Use flood-fill (BFS) to grow plates to desired sizes.
4. Assign each plate a random direction vector (motion).
5. At plate boundaries, classify interactions:
   - **Convergent** (plates colliding) → mountains, volcanoes, trenches.
   - **Divergent** (plates separating) → rift valleys, mid-ocean ridges.
   - **Transform** (plates sliding) → fault lines, earthquakes.
6. Propagate elevation rules outward from boundaries.

**Resources:**
- [Procedural Tectonic Planets (Cortial et al., 2019, CGF)](https://onlinelibrary.wiley.com/doi/10.1111/cgf.13614) — comprehensive academic treatment.
- [redblobgames.com planet generation](https://www.redblobgames.com/x/1843-planet-generation/) — accessible implementation guide.
- [FreezeDriedMangos realistic-planet-generation](https://github.com/FreezeDriedMangos/realistic-planet-generation-and-simulation) — open-source tectonic + weather + climate simulation.

---

## 3. Biome Distribution Algorithms

### 3.1 Whittaker Biome Diagram

The foundational tool for biome assignment. Maps two climate variables to biome type:
- **X-axis**: Annual precipitation (mm)
- **Y-axis**: Mean annual temperature (°C)

**Usage in Procedural Generation:**
1. Generate temperature map (driven by latitude, elevation, ocean proximity).
2. Generate precipitation map (driven by orographic lift, prevailing winds, ocean evaporation).
3. For each point on the map, look up `(temperature, precipitation)` in a discretized Whittaker lookup table → assign biome ID.

**Games Using It:** Dwarf Fortress, Minecraft, Azgaar's Fantasy Map Generator, and many indie games.

**Implementation Steps:**
1. Build a 2D lookup table discretizing the Whittaker diagram into ~15–20 biome types.
2. Add a noise layer to the biome boundaries for organic transitions.
3. Use biome adjacency smoothing to prevent single-cell biome islands.

### 3.2 Climate Simulation (Simplified)

More sophisticated than a pure lookup table — model actual climate drivers:

1. **Solar insolation**: Temperature decreases with latitude and elevation.
2. **Wind patterns**: Simulate prevailing wind direction; moisture-laden air rises over mountains, deposits rain (windward side wet, leeward side dry — "rain shadow").
3. **Ocean currents**: Warm/cold currents moderate coastal temperatures.
4. **Evapotranspiration**: Land biomes affect moisture locally.

**AutoBiomes (Springer, 2020):** Academic paper proposing a procedural multi-biome landscape generation pipeline with automatic biome transitions based on computed climate properties. The Whittaker diagram serves as a discretized lookup for `(temperature, precipitation) → biome ID`.

**Biome Generation Tool (MDPI, 2023):** Mixed-initiative software for procedural biome generation with designer control over parameters.

### 3.3 Biome Transitions and Adjacency

Raw Whittaker assignment produces harsh biome edges. To fix:
- Apply gaussian blur to the temperature/precipitation maps before lookup.
- Use a transition zone: cells near biome boundaries sample from both biomes.
- Blend textures/vegetation density at borders.
- Apply adjacency coherence rules: desert should not directly border Arctic tundra without a temperature gradient biome in between.

---

## 4. Procedural Flora and Fauna Generation

### 4.1 L-Systems (Lindenmayer Systems) for Plants

**Origin:** Developed by botanist Aristid Lindenmayer in 1968 to model plant growth.

**How It Works:**
- Define an alphabet of symbols (e.g., `F` = forward, `+` = turn left, `-` = turn right, `[` = push state, `]` = pop state).
- Define production rules (e.g., `F → F[+F][-F]F`).
- Apply rules iteratively to an axiom string (starting state).
- Interpret resulting string as 3D turtle graphics.

**Game Applications:**
- No Man's Sky uses L-systems for all plant and algae generation.
- SpeedTree (industry standard) uses L-system-derived branching for realistic tree growth.
- A 2024 VR game (JAIT journal) used L-systems for dynamic environment generation.

**Parameterization for Alien Plants:**
- Adjust branching angles, iteration depth, symbol probabilities.
- Add Superformula-based cross-sections for alien stem shapes.
- Combine with stochastic L-systems (probabilistic rules) for natural variation.

**Limitations:** L-systems alone don't account for physical constraints (gravity, light direction, structural integrity). Supplement with simple physics corrections.

### 4.2 Evolutionary/Genetic Algorithms for Creatures

**Approach:**
1. Define a genome: encoded body plan (segment count, limb attachment points, dimensions, joint constraints, sensory organs, color patterns).
2. Define fitness functions: locomotion ability, habitat suitability, ecological niche.
3. Run genetic algorithm: selection + crossover + mutation.
4. Validate output against coherence constraints (bilateral symmetry option, minimum locomotion speed, etc.).

**Karl Sims' Evolving Virtual Creatures (1994):** The foundational work. Demonstrated that simple genetic encodings of body graphs + neural controllers could evolve diverse locomotion strategies. Still highly cited.

**No Man's Sky Approach:**
- Uses "blueprint" descriptor pools rather than true evolution.
- Combinatorial assembly: sample from head pool, body pool, limb pool, tail pool.
- Apply validity checks at each assembly step.
- Add Superformula shaping for organic variation.
- Color/texture assigned from the planet's biome palette.

**Modern Enhancements:**
- Reinforcement Learning (RL) for creature movement: once a body plan is generated, train a locomotion controller using RL. This creates procedural animation that's physically valid.
- "Big Forest" game (2024 dev blog): procedural model generation + procedural animation combined.
- Species: ALRE (Steam): scientifically grounded real-time evolutionary simulation.

**Procedural Creature Generation for Games (Bournemouth MSc 2022):** Comprehensive academic treatment of the problem space, covering body segmentation, joint systems, animation rigs, and fitness functions.

### 4.3 Ecosystem Placement Rules

After generating flora/fauna types, place them on the planet:
- Sample a density map per species (driven by biome, altitude, moisture, temperature).
- Use Poisson disk sampling for natural spacing (avoids clumping and grid artifacts).
- Apply niche competition: dominant species suppress others in overlapping zones.
- Layer: ground cover → shrubs → trees → megaflora.
- Creature habitats: link fauna to their food sources and habitat biomes.

---

## 5. Mineral and Resource Distribution

While less publicly documented than terrain/biome systems, resource distribution follows established patterns:

### 5.1 Geological Realism Approach

Real mineral deposits form through specific geological processes:
- **Volcanic regions**: Sulfur, obsidian, rare metals (magma-driven deposition).
- **Oceanic/Coastal**: Salt, limestone, sedimentary minerals.
- **Mountain ranges**: Compressed metamorphic minerals, ore veins.
- **Desert/Arid**: Evaporite minerals (salts, carbonates).
- **Ancient craters**: Exotic/rare minerals from meteor impacts.

**Algorithm:**
1. Generate geological age map (how long each region has been tectonically active).
2. Map biome/terrain type to mineral type probability tables.
3. Use noise-based clustering to create deposit pockets rather than uniform distribution.
4. Apply rarity tiers: common minerals distributed broadly; rare minerals in specific geological niches only.

### 5.2 Game Design Approach (No Man's Sky Style)

- Each planet type has a predefined "resource profile" — a weighted table of which mineral types can spawn.
- Resources clustered in deposits using sphere-packing or noise-based density functions.
- Rare resources placed with sparser noise scales (low frequency = large, rare deposits).
- Faction/narrative considerations: some resources may be biased toward player progression gates.

### 5.3 Quad-Tree Resource Systems

For open-world games using quadtrees for LOD:
- At each successive LOD division, resource presence/density is evaluated.
- Higher LOD levels reveal resource type and quantity.
- Resource state (harvested/available) can be stored per leaf node.

---

## 6. Open-Source Tools and Libraries

### 6.1 Noise Libraries

| Library | Language | Features | Notes |
|---------|----------|----------|-------|
| **FastNoise2** (Auburn) | C++ | Perlin, Simplex, Value, Cellular, Domain Warp, GPU-ready | 2–3x faster than libnoise; the current standard |
| **FastNoiseLite** (Auburn) | C++, C#, Java, JS, HLSL, GLSL | Subset of FastNoise2; single-file, cross-platform | Best for web/Unity/Godot projects |
| **libnoise** | C++ | Perlin, Voronoi, Turbulence, Billow | Older; slower; good documentation; reference implementation |
| **OpenSimplex2** | Multiple | Improved Simplex without patent issues | Use for patent-safe simplex noise |
| **CUDA Noise** | CUDA C++ | GPU-accelerated Perlin, Simplex, Value | For GPU-only pipelines |

**Recommendation:** Use **FastNoiseLite** for portability; **FastNoise2** for maximum performance in C++.

### 6.2 Terrain Generation Software

| Tool | Type | Strengths | Use Case |
|------|------|-----------|----------|
| **World Machine** | Node-based | Industry standard; used by AAA studios; robust erosion | Offline terrain baking for game worlds |
| **Gaea** (QuadSpinner) | Node-based | GPU-based (very fast); modern UI; excellent erosion | Fast iteration; preferred by terrain artists |
| **Gaea 2** | Node-based | Gaea 2 released with Erosion_2, ecosystem design, optimized bake | Best modern terrain authoring tool |
| **Houdini** | Procedural DCC | Full procedural pipeline; VEX scripting; expensive | VFX + game hybrid pipelines |
| **World Creator** | Real-time | Real-time preview; good for beginners | Rapid prototyping |
| **Instant Terra** | Node-based | Fast; good GPU erosion | Alternative to World Machine/Gaea |

**Gaea vs World Machine:** Terrain artists prefer Gaea for speed and UI; World Machine for advanced features and pipeline integration. Gaea 2 is closing the gap significantly.

### 6.3 Open-Source Planet Generation Projects

| Project | Engine/Lang | Notes |
|---------|-------------|-------|
| **PlanetTechJS** | Three.js (JS) | Open-source planetary renderer; updated 2025 |
| **Godot Planet Generator** (Hoimar) | Godot | Terrain LOD; addon architecture |
| **UnityProceduralPlanets** (JakubNei) | Unity | GPU-mostly generation |
| **Veloren** | Rust/Bevy | Open-world voxel RPG with full procedural biome pipeline; active 2026 |
| **FreezeDriedMangos planet simulation** | Python | Tectonic plates + weather + climate + ocean currents |
| **RNGalaxy** (robertoost) | — | Procedural tectonic planet simulator |
| **Azgaar's Fantasy Map Generator** | Web/JS | Full climate + biome + political generation; highly regarded |
| **redblobgames planet generation** | Web demo | Excellent tutorial and reference implementation |

---

## 7. AI + Procedural Hybrid Approaches

The state of the art is moving toward hybrid systems that combine classical procedural generation with AI/ML techniques.

### 7.1 Diffusion Models for Level/Terrain Generation

**Procedural Level Generation with Diffusion Models from a Single Example (AAAI 2024):**
- Demonstrates using diffusion models trained on a single example level/map.
- Generates novel levels that maintain structural patterns from the example.
- Key insight: diffusion models can learn implicit constraints from examples without explicit rule encoding.

**DI-PCG: Diffusion-based Efficient Inverse Procedural Content Generation (CVPR 2025):**
- Inverse PCG: given a target appearance, automatically find procedural parameters that reproduce it.
- Enables "generation by example" — show the AI a reference, it finds the PCG parameters.
- Significant for artist workflows: iterate visually, not through parameter tweaking.

### 7.2 Reinforcement Learning-Enhanced WFC

**RL-WFC (GRAPP 2025):**
- Reformulates WFC as a Markov Decision Process.
- RL agent learns which tile to collapse at each step to maximize quality objectives.
- Biome-specific constraints (sparse layouts for forests, continuous paths for cities) trained as reward functions.
- Allows optimization of WFC outputs for arbitrary quality metrics.
- Significant advancement: traditional WFC is constraint-satisfaction only; RL adds quality optimization.

### 7.3 Neural Networks for Terrain Style Transfer

- Train on real-world elevation data (SRTM, LIDAR) to learn terrain characteristics.
- Apply learned style to procedurally generated base heightmaps.
- Effectively lets artists say "make it look like the Alps" or "make it look like Mars."

### 7.4 Generative Adversarial Networks (GANs) for Biome Texture

- StyleGAN variants applied to terrain texture synthesis.
- Seamless texture generation that tiles correctly across large surfaces.
- Can be conditioned on biome type for coherent texture families.

---

## 8. LLMs Driving Procedural Generation Parameters

This is an emerging and highly promising area as of 2024–2026.

### 8.1 LLMs as a PCG Parameter Interface

**Key Insight:** LLMs accept expressive natural language, making them ideal as a front-end for complex procedural parameter spaces. Instead of tweaking 200 noise parameters, a user says "Create a volcanic world with bioluminescent jungle valleys and crystal spires."

**How It Works:**
1. User describes desired world in natural language.
2. LLM parses intent → maps to PCG parameter schema (JSON/structured output).
3. PCG system uses those parameters to generate the world.
4. Optional feedback loop: show generated world to LLM, ask for critique, iterate.

**"One Trillion and One Nights" (Arthur Juliani, Medium):** Experiment using LLMs to generate procedural game worlds with rich characters, diverse settings, and compelling narratives as a procedural pipeline driven by natural language.

**Conversational Interactions with Procedural Generators using LLMs (FDG 2025):**
- Published at the 20th International Conference on Foundations of Digital Games.
- Demonstrates bidirectional conversational control of PCG systems via LLM.
- Players can describe what they want; system adapts in real-time.

### 8.2 LLMs for Lore and World Coherence

- LLMs tuned to game-specific semantics can generate consistent lore, faction histories, ecological explanations for why a biome exists where it does.
- "PCG via Generative AI" survey (arxiv 2407.09013): comprehensive review of how generative AI handles quests, lore, world-building with semantic coherence.
- Lore generated by LLM can feed back into PCG rules: if the LLM establishes "this world was ravaged by a comet strike," the terrain generator receives parameters for impact craters and ash biomes.

### 8.3 LLMs as Constraint Validators

- Generate planet → ask LLM to evaluate ecological coherence.
- "Does it make ecological sense for arctic tundra to border a hot desert with no transition zone? What's missing?"
- LLM suggests constraint fixes; system iterates.
- Acts as a "narrative/ecology editor" that catches impossible configurations.

### 8.4 Prompt-Driven Parameter Schema Design

For implementation, the key challenge is the **parameter schema** — defining a structured representation of all PCG parameters that an LLM can reliably populate:

```json
{
  "planet_type": "volcanic_jungle",
  "temperature_base_celsius": 45,
  "precipitation_mm_annual": 3200,
  "atmospheric_pressure_atm": 1.8,
  "tectonic_activity": "high",
  "biomes": [
    {"type": "volcanic_badlands", "coverage": 0.3},
    {"type": "bioluminescent_jungle", "coverage": 0.5},
    {"type": "crystal_fields", "coverage": 0.2}
  ],
  "flora_style": "alien_bioluminescent",
  "fauna_count": 12,
  "mineral_profile": ["sulfur", "obsidian", "rare_crystals"],
  "color_palette": "deep_purple_teal_orange"
}
```

LLMs (especially Claude, GPT-4-class models) reliably generate well-structured JSON from natural language descriptions when given a schema.

---

## 9. Constraint Systems for Coherent Planets

Coherence is the hardest problem in procedural generation. Technically valid content can be ecologically/aesthetically incoherent.

### 9.1 Biome Adjacency Constraints

**Adjacency Compatibility Matrix:**
Define which biomes can border each other (and with what transition zones):

```
Tropical Rainforest → Tropical Savanna (OK)
Tropical Rainforest → Arctic Tundra (INVALID — needs temperature gradient biomes)
Desert → Temperate Forest (needs scrubland/chaparral transition)
Alpine → Subalpine Forest → Temperate Forest (valid gradient chain)
```

**Implementation:** WFC-style constraint propagation enforces adjacency rules when placing biomes. A biome cell can only be assigned a type compatible with all its assigned neighbors.

### 9.2 Ecosystem Logic Rules

- **Food chains must be complete:** If apex predators exist, herbivores must exist, and suitable vegetation must exist.
- **Species habitat requirements must be met:** Aquatic fauna requires water bodies. Arboreal fauna requires forest biomes.
- **Biomass pyramid constraints:** Flora density must support herbivore density must support predator density.
- **Endemic species:** Rare species only in specific biome + altitude + moisture conditions.

### 9.3 Geological Coherence Rules

- Mountains exist at tectonic convergence zones.
- Deserts exist in rain shadows of mountain ranges or at subtropical latitudes.
- Rivers flow downhill; delta biomes exist at river mouths.
- Ocean depth correlates with distance from continental shelf.
- Volcanic biomes appear near tectonic hotspots.

### 9.4 Rule Implementation Strategies

**Hard Constraints (must satisfy):**
- Implemented as pre-generation validation passes.
- Reject and regenerate if violated.

**Soft Constraints (prefer to satisfy):**
- Implemented as weighted scoring functions.
- Penalize violations but allow them if trade-offs justify it.

**Hierarchical Generation:**
- Generate macro features first (tectonics, climate zones).
- Each subsequent layer inherits constraints from parent layers.
- Prevents bottom-up inconsistencies: individual terrain features know their climate context.

**AutoBiomes (Springer Nature, 2020):** Multi-biome landscape generation with automatic constraint propagation between biome zones — good reference implementation.

---

## 10. Existing AI + Procedural Planet Generation Projects

### 10.1 Production Games

- **No Man's Sky** (Hello Games): Largest-scale production system. Pure procedural, no ML. Uses deterministic seeds + layered noise + grammar-based creatures.
- **Dwarf Fortress** (Bay 12 Games): Full climate simulation, tectonic history, biome generation, civilizational history — all procedural, no ML.
- **Minecraft**: Simplex noise terrain + Whittaker biome distribution. Simple but massively influential.
- **Veloren**: Open-source voxel RPG; full procedural world with biomes, civilizations. Active development 2026.

### 10.2 Research/Academic Projects

- **Procedural Tectonic Planets** (Cortial et al., CGF 2019): Planet-scale tectonic simulation for game worlds.
- **Procedural Generation of Geographically Consistent Worlds and Biomes** (Bednarek, 2019): Master's thesis combining climate simulation + Whittaker biomes.
- **RL-WFC** (GRAPP 2025): RL-enhanced WFC for biome layout optimization.
- **DI-PCG** (CVPR 2025): Diffusion-based inverse procedural content generation.
- **WFC + SRTM terrain** (arxiv 2412.04688, Dec 2024): WFC adapted for realistic terrain heightmaps.

### 10.3 Open-Source Tools with AI Integration

- **Azgaar's Fantasy Map Generator**: Web-based full-pipeline world gen (climate, biomes, political, cultural). Highly sophisticated.
- **PlanetTechJS**: THREE.js-based procedural planet renderer (updated 2025).
- **FreezeDriedMangos planet simulation**: Python; tectonic + weather + climate + ocean currents.
- **Godot Planet Generator** (Hoimar): Terrain LOD planet addon for Godot.

---

## 11. Key Research Papers (2024–2026)

| Year | Title | Venue | Relevance |
|------|-------|-------|-----------|
| 2025 | Reinforcement Learning-Enhanced Procedural Generation for Dynamic Narrative-Driven AR Experiences | GRAPP 2025 | RL + WFC + biome constraints |
| 2025 | DI-PCG: Diffusion-based Efficient Inverse Procedural Content Generation | CVPR 2025 | Diffusion models for inverse PCG |
| 2025 | Conversational Interactions with Procedural Generators using LLMs | FDG 2025 | LLMs driving PCG parameters |
| 2024 | Game Generation via Large Language Models | arXiv 2404.08706 | LLM-based game world generation |
| 2024 | Utilizing WaveFunctionCollapse for Procedural Generation of Terrains using SRTM Data | arXiv 2412.04688 | WFC + real terrain data |
| 2024 | Procedural Content Generation via Generative AI | arXiv 2407.09013 | Survey of AI-based PCG techniques |
| 2024 | Real-Time Terrain Enhancement with Controlled Procedural Patterns | CGF 2024 | Procedural erosion patterns |
| 2023 | Large-Scale Terrain Authoring through Interactive Erosion Simulation | ACM TOG 2023 | Artist-controllable erosion at scale |
| 2019 | Procedural Tectonic Planets | CGF 2019 | Planet-scale tectonic simulation |

---

## 12. Recommendations for This Project

Based on this research, here is a recommended architecture for a 3D procedural planet generator:

### Layered Generation Pipeline

```
1. Planet Meta-Parameters (from user prompt / LLM)
   └── Planet type, age, distance from star, atmospheric composition

2. Macro-Geology (Tectonic Simulation)
   └── Voronoi plate tessellation → collision types → elevation map
   └── Tools: Procedural Tectonic Planets algorithm, Voronoi + BFS

3. Climate Simulation
   └── Solar insolation (latitude/elevation) → temperature map
   └── Orographic precipitation model → moisture map
   └── Whittaker lookup table → biome ID map

4. Terrain Detail (Noise + Erosion)
   └── FastNoise2 layered fBm with domain warping
   └── Particle-based hydraulic erosion (GPU-accelerated)
   └── Per-biome terrain parameterization

5. Biome Placement + Constraint Validation
   └── WFC adjacency rules for coherent biome borders
   └── Hard constraint validation (food chains, geological logic)

6. Flora Generation
   └── Stochastic L-systems parameterized per biome
   └── Poisson disk sampling for natural placement

7. Fauna Generation
   └── Blueprint descriptor pools (No Man's Sky approach)
   └── Superformula body shaping
   └── RL locomotion controllers for animation

8. Resource Distribution
   └── Geological type → mineral probability tables
   └── Noise-clustered deposit placement

9. LLM Integration Layer
   └── Natural language → parameter schema (JSON)
   └── Post-generation coherence validation
   └── Lore/narrative generation
```

### Technology Recommendations

- **Noise**: FastNoiseLite (if web/multi-platform) or FastNoise2 (if C++)
- **Terrain Authoring**: Gaea 2 for offline reference terrain baking
- **Flora**: Custom stochastic L-system engine; reference SpeedTree API
- **Biomes**: Whittaker lookup + WFC adjacency constraints
- **LLM Interface**: Claude API (claude-opus-4-6 for complex world descriptions; claude-sonnet-4-6 for parameter generation)
- **Constraint System**: Hierarchical validation passes per generation layer

### Key Risk Areas

1. **Coherence vs. Performance**: Full constraint validation is expensive. Consider sampling-based validation for real-time generation.
2. **LLM Latency**: LLM calls for parameter generation add ~1–3s. Pre-generate or cache for interactive use.
3. **Alien Aesthetics**: Generic noise + Whittaker produces Earth-like planets. Need specialized noise functions + non-Earth biome types for alien worlds.
4. **Creature Animation**: Procedural animation for diverse body plans is an unsolved hard problem; consider pre-baked animation clips for body plan archetypes.

---

## 13. Sources

- [No Man's Sky Procedural Generation Wiki](https://nomanssky.fandom.com/wiki/Procedural_generation)
- [GDC Vault: Continuous World Generation in No Man's Sky](https://www.gdcvault.com/play/1024265/Continuous-World-Generation-in-No)
- [The Algorithms of No Man's Sky — Rambus](https://www.rambus.com/blogs/the-algorithms-of-no-mans-sky-2/)
- [What the Code of No Man's Sky Says About Procedural Generation — Game Developer](https://www.gamedeveloper.com/programming/what-the-code-of-i-no-man-s-sky-i-says-about-procedural-generation)
- [WFC Terrain with SRTM Data — arXiv 2412.04688](https://arxiv.org/abs/2412.04688)
- [Wave Function Collapse Original — GitHub mxgmn](https://github.com/mxgmn/WaveFunctionCollapse)
- [Whittaker Diagram — PCG Wiki](http://pcg.wikidot.com/pcg-algorithm:whittaker-diagram)
- [AutoBiomes: Procedural Multi-Biome Landscapes — Springer](https://link.springer.com/article/10.1007/s00371-020-01920-7)
- [Biome Generation Tool — MDPI Applied Sciences](https://www.mdpi.com/2076-3417/13/14/8070)
- [Procedural Tectonic Planets — CGF 2019 (Wiley)](https://onlinelibrary.wiley.com/doi/10.1111/cgf.13614)
- [Planet Generation on a Sphere — redblobgames](https://www.redblobgames.com/x/1843-planet-generation/)
- [Realistic Planet Generation Simulation — GitHub FreezeDriedMangos](https://github.com/FreezeDriedMangos/realistic-planet-generation-and-simulation)
- [RL-Enhanced Procedural Generation — GRAPP 2025 (arXiv)](https://arxiv.org/html/2501.08552v1)
- [DI-PCG — CVPR 2025](https://openaccess.thecvf.com/content/CVPR2025/papers/Zhao_DI-PCG_Diffusion-based_Efficient_Inverse_Procedural_Content_Generation_for_High-quality_3D_CVPR_2025_paper.pdf)
- [Procedural Level Generation with Diffusion Models — AAAI 2024](https://ojs.aaai.org/index.php/AAAI/article/view/28865)
- [PCG via Generative AI Survey — arXiv 2407.09013](https://arxiv.org/html/2407.09013v1)
- [Game Generation via LLMs — arXiv 2404.08706](https://arxiv.org/abs/2404.08706)
- [Conversational Interactions with Procedural Generators using LLMs — FDG 2025 (ACM)](https://dl.acm.org/doi/10.1145/3723498.3723788)
- [One Trillion and One Nights (LLM PCG) — Arthur Juliani](https://awjuliani.medium.com/one-trillion-and-one-nights-e215d82f53e2)
- [FastNoiseLite — GitHub Auburn](https://github.com/Auburn/FastNoiseLite)
- [Fractal Brownian Motion — The Book of Shaders](https://thebookofshaders.com/13/)
- [Terrain from Noise — redblobgames](https://www.redblobgames.com/maps/terrain-from-noise/)
- [Hydraulic Erosion Simulation — JobTalle](https://jobtalle.com/simulating_hydraulic_erosion.html)
- [GPU Terrain Erosion Models — Daydreamsoft](https://www.daydreamsoft.com/blog/gpu-optimized-terrain-erosion-models-for-procedural-worlds-building-hyper-realistic-landscapes-at-scale)
- [Large-Scale Terrain Authoring — ACM TOG](https://dl.acm.org/doi/10.1145/3592787)
- [Real-Time Terrain Enhancement — CGF 2024 (Wiley)](https://onlinelibrary.wiley.com/doi/10.1111/cgf.14992)
- [Procedural Creature Generation — Bournemouth MSc 2022](https://nccastaff.bournemouth.ac.uk/jmacey/MastersProject/MSc22/01/ProceduralCreatureGenerationandAnimationforGames.pdf)
- [Procedural Creature Progress 2021–2024 — runevision blog](https://blog.runevision.com/2025/01/procedural-creature-progress-2021-2024.html)
- [L-Systems Wikipedia](https://en.wikipedia.org/wiki/L-system)
- [L-System VR Game — JAIT 2024](https://jait.us/show-236-1495-1.html)
- [World Machine Official Site](https://www.world-machine.com/)
- [Gaea (QuadSpinner) Official Site](https://quadspinner.com/)
- [Godot Planet Generator — GitHub Hoimar](https://github.com/Hoimar/Planet-Generator)
- [Unity Procedural Planets — GitHub JakubNei](https://github.com/JakubNei/UnityProceduralPlanets)
- [Veloren Open World RPG](https://veloren.net/)
- [Procedural Generation of Geographically Consistent Worlds — Bednarek 2019 PDF](https://jakubkowalski.tech/Supervising/Bednarek2019ProceduralGeneration.pdf)
- [Overview of Modern Algorithms for World Procedural Generation — CSSESW 2024 PDF](https://cssesw.easyscience.education/cssesw2024/CSSESW2024/paper21.pdf)
