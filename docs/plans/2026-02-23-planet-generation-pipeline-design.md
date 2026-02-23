# Planet Generation Pipeline — Design Document

**Date:** 2026-02-23
**Status:** Approved
**Goal:** AI-powered planet asset generation system for isometric 3D games (Diablo 4 style). Every planet is unique.

---

## Design Parameters

| Parameter | Decision |
|---|---|
| Target Engine | Unreal Engine 5 (FBX, Nanite, Lumen, Material Instances) |
| Uniqueness Level | Structural variation — different silhouettes/shapes per planet |
| Operating Modes | Factory (batch, agent-curated) + Designer (interactive, human-curated) |
| Infrastructure | Hybrid local GPU (workstation RTX 4090/A6000) + cloud APIs |
| Style Control | Guided chaos — broad constraints, AI generates freely, curator filters |
| Per-Planet Scale | Medium (~200-500 unique assets, 3-5 biomes) |
| Generation Time | ~30-45 min per planet |
| Batch Target | 1000 planets in ~3-4 weeks (single workstation) |

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────────┐
│                    PLANET SPEC LAYER                     │
│  Natural Language → LLM → Planet Schema (JSON)          │
│  OR: Designer UI → Parameter Sliders → Planet Schema    │
│  OR: Random Seed → Deterministic Schema                 │
└──────────────────────┬──────────────────────────────────┘
                       ▼
┌─────────────────────────────────────────────────────────┐
│                 PROCEDURAL FOUNDATION                    │
│  Terrain (noise + erosion) → Biome Map (Whittaker+WFC) │
│  → Climate/Geology Maps → Resource Distribution         │
└──────────────────────┬──────────────────────────────────┘
                       ▼
┌─────────────────────────────────────────────────────────┐
│                 ASSET GENERATION LAYER                   │
│  Per-biome, parallel generation:                        │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌───────────┐ │
│  │  Flora   │ │  Fauna   │ │ Minerals │ │Structures │ │
│  │ L-sys+AI │ │ Full AI  │ │ Full AI  │ │ Full AI   │ │
│  └────┬─────┘ └────┬─────┘ └────┬─────┘ └─────┬─────┘ │
│       └─────────┬───┴───────┬────┘             │       │
│                 ▼           ▼                   ▼       │
│           Texture/PBR Generation (FLUX + CHORD)         │
└──────────────────────┬──────────────────────────────────┘
                       ▼
┌─────────────────────────────────────────────────────────┐
│              VALIDATION & POST-PROCESSING                │
│  Poly budget check → LOD generation → UV validation     │
│  → Palette enforcement → Collision mesh → Naming        │
│  → Agent/Human curation gate                            │
└──────────────────────┬──────────────────────────────────┘
                       ▼
┌─────────────────────────────────────────────────────────┐
│                 EXPORT & PACKAGING                       │
│  FBX + PBR textures → Unreal-ready asset package        │
│  Per-planet folder with manifest + metadata              │
└─────────────────────────────────────────────────────────┘
```

---

## 1. Planet Specification System

Every planet starts as a Planet Schema — a structured JSON document that drives all downstream generation.

### Three Input Paths

**Path A — Natural Language (LLM-driven):**

```json
{
  "seed": 8472910,
  "planet_class": "volcanic_jungle",
  "star_distance_au": 0.8,
  "gravity_g": 1.3,
  "atmosphere": "thick_toxic",
  "biomes": [
    {"type": "volcanic_badlands", "coverage": 0.30, "elevation": "high"},
    {"type": "bioluminescent_jungle", "coverage": 0.45, "elevation": "low"},
    {"type": "crystal_fields", "coverage": 0.15, "elevation": "mid"},
    {"type": "toxic_ocean", "coverage": 0.10, "elevation": "sea_level"}
  ],
  "flora_density": "dense",
  "fauna_hostility": "high",
  "fauna_count": 12,
  "mineral_profile": ["sulfur", "obsidian", "luminite_crystal", "volcanic_glass"],
  "color_palette": {
    "primary_hue_range": [270, 320],
    "secondary_hue_range": [160, 200],
    "saturation_range": [0.4, 0.9],
    "value_range": [0.2, 0.8]
  },
  "terrain_params": {
    "roughness": 0.7,
    "erosion_intensity": 0.4,
    "tectonic_activity": "high",
    "water_level": 0.25
  }
}
```

**Path B — Designer UI:** Sliders and dropdowns map directly to schema fields.

**Path C — Random Seed:** Deterministic function maps seed to schema using weighted random distributions.

### Key Design Decisions

- Schema is the single source of truth — every downstream system reads from it
- Schema is versioned (breaking changes get a new version, old planets remain reproducible)
- Biome types from an extensible biome registry (~30-50 biome definitions)
- LLM runs a coherence check after schema generation

---

## 2. Terrain & Biome Generation (Procedural Layer)

Fully procedural, fast, deterministic.

### Terrain Pipeline

1. **Tectonic Simulation** (Voronoi plates) → macro elevation map
2. **Climate Simulation** → temperature map (latitude + elevation + ocean proximity) + precipitation map (orographic model + prevailing winds)
3. **Biome Assignment** → Whittaker lookup (temp x precip → biome ID) + WFC adjacency pass + smooth transitions
4. **Detail Terrain** (per-biome) → FastNoise2 layered fBm with domain warping + particle-based hydraulic erosion (GPU-accelerated)
5. **Feature Placement Maps** → flora density, fauna habitat zones, mineral deposits, structure sites (all Poisson-sampled)

### Output

- Heightmap (16-bit, tileable for Unreal Landscape)
- Biome ID map (indexed color)
- Climate maps (temperature, precipitation, wind)
- Placement maps (flora density, fauna zones, mineral deposits, structure sites)
- All deterministic from planet seed

### Performance

~30-60 seconds per planet on workstation hardware. Python orchestrator calling FastNoise2 (C++ via bindings).

---

## 3. Asset Generation Layer

### Per-Planet Asset Budget

| Category | Per Biome | x 3-5 Biomes | Total |
|---|---|---|---|
| Flora (trees, plants, grass) | 15-25 | 60-100 | ~80 |
| Fauna (creatures) | 2-4 | 8-16 | ~12 |
| Minerals/Rocks | 10-15 | 40-60 | ~50 |
| Structures (ruins, formations) | 3-5 | 12-20 | ~15 |
| Terrain textures (tiling PBR) | 4-6 | 16-24 | ~20 |
| Ground scatter (pebbles, debris) | 10-15 | 40-60 | ~50 |
| **Total** | | | **~200-300** |

Variants (color/scale tweaks) push to ~400-500 without additional AI generation.

### 3A: Flora (Hybrid — L-Systems + AI Texturing)

1. LLM generates flora concept descriptions per biome
2. Concept art generation (FLUX / ComfyUI) with ControlNet Depth + IP-Adapter palette conditioning
3. Structural mesh — two paths:
   - **Path A (simple flora):** Stochastic L-system → Blender Python mesh generation
   - **Path B (complex flora):** Concept image → TRELLIS.2 or Tripo API → raw mesh
4. Texturing: Concept image → CHORD → full PBR set → palette snap pass
5. Post-process (Blender headless): retopo, UV cleanup, LOD gen, collision, FBX export

Per-flora time: ~2-5 min (L-system), ~5-10 min (AI 3D)

### 3B: Fauna (Full AI)

1. LLM generates creature briefs (biome, hostility, ecological niche, physical traits)
2. Concept art (FLUX) — front + side + 3/4 view reference sheet, CLIP-scored
3. 3D generation: Tripo v3 API (primary) or TRELLIS.2 (local fallback)
4. PBR texturing via CHORD + palette enforcement
5. Post-process: retopo to 5K-20K, LOD chain (LOD0-2), collision capsule, FBX export
6. Optional stretch goal: Rodin v2 for quad-topology rigging-ready variant

Per-fauna time: ~10-20 min. Generate 2-3 candidates, CLIP-score, send best to 3D. ~30-40% reject rate expected.

### 3C: Minerals & Rocks (Full AI)

1. LLM generates mineral descriptions
2. Direct 3D generation via Tripo v3 API (batch, 10-15 per call) — skip concept art
3. PBR from Tripo output + palette snap + emissive map for glowing minerals
4. Post-process: LOD gen, collision (convex hull), size variants (0.5x/1x/1.5x), FBX export

Per-mineral time: ~3-5 min. Batch-friendly.

### 3D: Structures (Full AI)

1. LLM generates structure briefs
2. Concept art (FLUX) — isometric 3/4 view
3. 3D generation: Tripo v3 or TRELLIS.2
4. Post-process: retopo to 5K-15K, PBR via CHORD, snap to 2m grid, LOD chain, FBX export

### 3E: Terrain Textures (AI-Generated Tiling PBR)

1. Per-biome tiling texture generation (ComfyUI + FLUX, tiling mode enabled)
2. CHORD → full PBR map set + Real-ESRGAN upscale to 2K
3. Automated seamlessness validation (render 2x2 grid, check seams)
4. Export as Unreal Material Instance parameters

Per-texture time: ~1-2 min. Fully local.

### Generation Backend Routing

```
asset_request →
  if local_gpu_available AND asset_type in [texture, flora]:
    → Local (ComfyUI / TRELLIS.2)
  if batch_queue > 20 OR asset_type in [fauna, structure]:
    → Cloud (Tripo API / Replicate)
  if cloud_rate_limited:
    → Local fallback
```

Swappable backends via config. Same interface, different providers.

---

## 4. Validation & Post-Processing

### Automated Validation (Hard Gates)

Run in Blender headless via Python on every asset:

**Geometry checks:**
- Tri count <= budget for asset class + LOD level
- No degenerate tris, non-manifold edges, flipped normals
- Bounding box within expected range per asset class

**UV checks:**
- All shells within 0-1 UV space
- No unintentional overlaps
- Texel density within +/-20% of target
- Lightmap UV channel present (UV1)

**Texture checks:**
- All PBR maps present (albedo, normal, roughness minimum)
- Resolution is power of 2, within range for asset class
- No corrupt/blank files

**Palette check:**
- Sample albedo → extract HSV histogram
- >=85% of pixels within biome palette HSV ranges

**Structural checks:**
- LOD0 + LOD1 present (LOD2 required for fauna)
- Collision mesh present and simpler than LOD0
- Pivot at center-bottom, transforms applied
- Naming matches `SM_[Biome]_[Category]_[Name]_[Variant]`

On failure: retry up to 2x with adjusted prompts. After 2 failures, flag for manual review.

### Curation Gate

**Factory Mode (Agent Curator):**
- CLIP similarity score against biome reference (auto-reject < 0.6, flag 0.6-0.75, auto-approve > 0.75)
- Silhouette readability check (128x128 silhouette render)
- Cross-asset duplicate check (perceptual hash, reject hamming distance < 5)

**Designer Mode (Human Curator):**
- Gallery view, approve/reject/regenerate per asset
- "Regenerate similar" and "Lock" controls
- Batch approve by category

### Post-Processing Pipeline

1. LOD generation (Simplygon or Blender Decimate)
2. Collision mesh generation (box/capsule/convex hull per asset type)
3. Texture finalization (palette snap, upscale, mipmap gen)
4. Metadata tagging (sidecar JSON per asset with full provenance)

---

## 5. Pipeline Orchestration

### Architecture

- **Orchestrator:** Python + FastAPI (REST API) + Typer (CLI)
- **Task Queue:** Celery + Redis with priority lanes (HIGH: interactive, NORMAL: batch, LOW: retries)
- **Workers:** LocalGPU (ComfyUI/TRELLIS/FLUX/CHORD), CloudAPI (Tripo/Replicate/BFL), Blender (headless), LLM (Claude API)
- **Database:** PostgreSQL (planet specs, asset metadata, approval status, audit trail)
- **Storage:** Local filesystem, structured `/planets/{seed}/` hierarchy

### Factory Mode Flow

```
Input: list of N seeds
Per seed (parallelized):
  1. Generate planet spec          (~2 sec, LLM)
  2. Generate terrain + biome maps (~30-60 sec, local)
  3. Decompose into asset tasks    (~1 sec)
  4. Fan out to workers            (parallel)
  5. Collect results, validate     (~5 min)
  6. Agent curation pass           (~2 min)
  7. Post-process approved assets  (~10 min)
  8. Package planet                (~1 min)

Per-planet: ~30-45 min
1000 planets: ~3-4 weeks (single workstation, parallelizable)
```

---

## 6. Technology Stack

### Generation Backends

| Backend | Role | Local/Cloud | Cost |
|---|---|---|---|
| ComfyUI | 2D generation orchestration | Local | Free |
| FLUX.1 schnell | Primary image generation | Local | Free (Apache 2.0) |
| TRELLIS.2 (4B) | Image-to-3D (flora, structures) | Local | Free (open source) |
| CHORD | PBR map extraction | Local (ComfyUI nodes) | Free (Ubisoft OSS) |
| Real-ESRGAN | Texture upscaling | Local | Free |
| Tripo v3 API | 3D gen (fauna, minerals, structures) | Cloud | ~$20/mo + per-asset |
| Replicate | Overflow models | Cloud | Pay-per-use |
| BFL API | FLUX.2 pro for hero assets | Cloud | Pay-per-use |
| Claude API | Planet specs, coherence, creature briefs | Cloud | Per-token |

### Processing & Validation

| Tool | Role |
|---|---|
| Blender 4.x (headless) | Mesh processing, L-systems, LOD, validation, preview renders |
| FastNoise2 | Terrain noise generation (C++ with Python bindings) |
| Simplygon | LOD chain generation (Blender Decimate as free alt) |
| OpenCV / Pillow | Palette validation, texture analysis |
| CLIP (open_clip) | Style scoring for agent curation |
| V-HACD | Convex hull decomposition for collision meshes |

---

## 7. Unreal Engine Export Format

### Planet Package Structure

```
/planets/{seed}/
├── spec.json
├── manifest.json
├── terrain/
│   ├── heightmap_16bit.png
│   ├── biome_map.png
│   ├── splatmap_layer0.png
│   ├── splatmap_layer1.png
│   └── placement_maps/
├── assets/
│   ├── flora/     (SM_*.fbx + T_*.png per asset)
│   ├── fauna/
│   ├── minerals/
│   ├── structures/
│   └── scatter/
├── materials/
│   ├── terrain/   (tiling PBR sets per biome)
│   └── material_params.json
├── previews/
│   ├── planet_overview.png
│   ├── biome_previews/
│   └── asset_thumbnails/
└── unreal_import/
    ├── import_config.json
    └── data_table.csv
```

### Unreal Integration

- FBX with embedded LODs (auto-detected via `_LOD0`/`_LOD1` naming)
- Collision meshes as `UCX_` prefixed meshes in FBX
- Master materials in UE project; planet assets use Material Instances
- Heightmap import via UE Landscape system; splatmaps drive layer weights
- Density maps → UE PCG Framework for runtime flora/rock scattering
- Static meshes auto-enrolled in Nanite (LODs as fallback)
- Manifest JSON serves as the import contract

---

## Key Risks

| Risk | Mitigation |
|---|---|
| Fauna 3D quality inconsistent | Generate 2-3 candidates, CLIP-score, take best. Budget for ~30-40% reject rate |
| Style drift across biomes | Palette enforcement + CLIP scoring. No LoRA training needed for guided chaos approach |
| Flora leaf geometry weakness | Use L-systems for foliage structure; AI only for trunk/macro shapes. Texture detail carries the rest |
| Cloud API rate limits/downtime | Local fallback for all asset types. Queue absorbs burst |
| Pipeline complexity | Modular architecture — each component testable independently. Start with minerals (easiest), add categories incrementally |
| 1000-planet batch time | Parallelizable across machines. Cloud burst capacity for deadline pressure |

---

## Research References

Full research documents available in `/research/`:
- `3d-generation-tools.md` — AI 3D model generation landscape
- `2d-texture-generation.md` — AI texture and PBR generation tools
- `procedural-generation.md` — Procedural terrain, biome, flora, fauna systems
- `isometric-asset-pipeline.md` — Isometric game asset constraints and pipeline requirements
