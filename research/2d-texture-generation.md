# AI 2D / Texture Generation for Game Assets — Research Notes

*Research date: February 2026. Information reflects tools and capabilities available through early 2026.*

---

## Table of Contents

1. [Overview](#overview)
2. [Core AI Image Generation Platforms](#core-ai-image-generation-platforms)
3. [Seamless / Tileable Texture Generation](#seamless--tileable-texture-generation)
4. [PBR Material Generation](#pbr-material-generation)
5. [Sprite Sheet and Isometric Asset Generation](#sprite-sheet-and-isometric-asset-generation)
6. [Style Consistency and ControlNet](#style-consistency-and-controlnet)
7. [Concept Art to Asset Pipelines](#concept-art-to-asset-pipelines)
8. [Color Palette Enforcement](#color-palette-enforcement)
9. [Batch Generation and API Access](#batch-generation-and-api-access)
10. [Resolution, Quality, and Upscaling](#resolution-quality-and-upscaling)
11. [Specialized Game Texture / Sprite Tools](#specialized-game-texture--sprite-tools)
12. [Planet and Space Texture Generation](#planet-and-space-texture-generation)
13. [Open Source and Self-Hosted Options](#open-source-and-self-hosted-options)
14. [Tool Comparison Summary](#tool-comparison-summary)
15. [Recommendations for a 3D Planet Generator Pipeline](#recommendations-for-a-3d-planet-generator-pipeline)
16. [Sources](#sources)

---

## Overview

AI-powered 2D and texture generation has matured significantly by 2025-2026. The landscape now includes:

- **Foundation models** (Stable Diffusion, Flux, DALL-E 3, Midjourney) that excel at general image synthesis
- **Domain-specific pipelines** (Scenario, Leonardo AI, Meshy) purpose-built for game asset production
- **PBR-aware generators** that produce full albedo + normal + roughness + metallic map sets
- **ControlNet and LoRA ecosystems** for enforcing consistent style across asset batches
- **Open-source ComfyUI workflows** enabling fully automated, batch-scale production pipelines

The key challenge in 2025-2026 is not raw image quality (now very high) but *consistency* across many generated assets — maintaining a shared style, palette, and material logic.

---

## Core AI Image Generation Platforms

### Stable Diffusion (SDXL / SD 3.5)

- **Provider:** Stability AI (open weights), community ecosystem
- **Strengths:** Maximum flexibility, fine-tunable with LoRA, huge community model library (Civitai), runs locally
- **SDXL LoRA:** Can be fine-tuned on as few as 15–30 images with 12 GB VRAM. LoRA files are 50–200 MB vs. the 6 GB+ base model. Key tool: [Kohya SS](https://github.com/kohya-ss/sd-scripts)
- **Game texture use:** Industry standard for custom-style texture workflows; large library of texture-specific checkpoints
- **Cost:** Free (self-hosted); cloud APIs via Replicate, Segmind, RunPod

### Flux (Black Forest Labs)

- **Provider:** [Black Forest Labs](https://bfl.ai/)
- **Models:** FLUX.1 [schnell] (Apache 2.0 open weights), FLUX.1 [dev], FLUX.1 [pro], FLUX.2 (released Nov 2025)
- **Strengths:** State-of-the-art prompt adherence, photorealistic material reproduction (fabric, metal, glass), strong spatial composition
- **FLUX.2:** Added Pro, Flex, Dev, and Apache 2.0-licensed Klein variants
- **API:** Simple REST API from Black Forest Labs for production workloads; also on [Replicate](https://replicate.com/collections/flux)
- **Game use:** Excellent for high-fidelity material textures; community actively building game-specific workflows
- **Cost:** Free API trial (Together AI offered 3 months free); paid tiers via BFL and Replicate

### DALL-E 3 (OpenAI)

- **Provider:** [OpenAI](https://platform.openai.com/docs/models/dall-e-3)
- **Resolutions:** 1024x1024, 1024x1792, 1792x1024
- **Strengths:** Excellent prompt adherence, easy API integration, auto-refines prompts
- **Limitations:** Most limited customization of the major platforms; no seamless tile enforcement; no LoRA; no ControlNet. Primarily useful for concept exploration
- **API:** Straightforward REST API; supports batch via async calls
- **Cost:** Pay-per-image via OpenAI API

### Midjourney V7

- **Provider:** Midjourney (web and Discord)
- **Version:** V7 became the default model in June 2025
- **Style Reference system:** `--sref URL` or drag-drop in web UI; `--sw 0-1000` controls strength (default 100)
- **Omni Reference (V7):** Reference images can guide subject/character appearance as well as style
- **Game use:** Best for moody, stylized concept art; strong at environmental and character concepting
- **Limitations:** No local/self-hosted option; limited API access (no official batch API); not ideal for pipeline automation
- **Cost:** Subscription-based ($10–$120/month tiers)

### Leonardo AI

- **Provider:** [Leonardo.ai](https://leonardo.ai/)
- **Strengths:** Custom model training on house style; "prompt + reference image" feature for cross-asset consistency; style lock and reference matching
- **2025 updates:** Motion 2.0 (video), Flux Elements Training for custom brand style models
- **Game-specific:** Built-in support for isometric assets, tilesets, concept art; active game developer community
- **Style training:** Train models on in-house assets for consistent character + environment sets
- **Cost:** Free tier (150 tokens/day); Pro from ~$12/month

---

## Seamless / Tileable Texture Generation

### Tiled Diffusion (CVPR 2025)

- **Paper/Repo:** [GitHub - madaror/tiled-diffusion](https://github.com/madaror/tiled-diffusion)
- **Description:** CVPR 2025 paper introducing a principled approach to seamlessly tileable diffusion output. Supports self-tiling and many-to-many tile connections for complex patterns
- **Use cases:** Game tilesets, environment textures, 360° panoramas
- **Status:** Official open-source implementation available

### Stable Diffusion Tiling

- **Mechanism:** Enable the "Tiling" option in AUTOMATIC1111 or ComfyUI. Works at generation time — the model generates with circular boundary conditions
- **Prompt tips:** Add "seamless pattern," "tileable texture," "seamless tile" to prompts
- **Seam fixing:** Generate at higher resolution; use inpainting at seam edges; post-process with offset-clone technique
- **Reference:** [How to Make Seamless Textures with Stable Diffusion - Next Diffusion](https://www.nextdiffusion.ai/tutorials/how-to-make-seamless-textures-with-ai-stable-diffusion)

### Material-Diffusion-SDXL

- **Source:** [aimodels.fyi](https://www.aimodels.fyi/models/replicate/material-diffusion-sdxl-pwntus)
- **Description:** SDXL checkpoint specifically optimized for tileable PBR-ready textures for 3D applications

### Style3D AI / Other Online Tools

- **[Style3D AI](https://www.style3d.ai/blog/what-are-the-best-free-ai-seamless-texture-generators/)** — Web-based, good for fabric/material textures
- **[WithPoly](https://poly.ai)** — Free browser tool; generates photorealistic PBR textures up to 8K resolution from prompts
- **[GenPBR](https://genpbr.com/)** — Free, focused on PBR maps with tileable output

### Generating Tilesets

- [Boris the Brave (Feb 2025)](https://www.boristhebrave.com/2025/02/04/generating-tilesets-with-stable-diffusion/) — Detailed guide on generating multi-tile sets with consistent borders using inpainting workflows
- Dream Textures (Blender plugin): [GitHub - carson-katri/dream-textures](https://github.com/carson-katri/dream-textures) — Runs Stable Diffusion inside Blender, can generate tiling textures directly on 3D surfaces

---

## PBR Material Generation

Physically-Based Rendering material sets typically include: Albedo (Diffuse), Normal Map, Roughness, Metallic, Height/Displacement, Ambient Occlusion.

### Leading AI PBR Generators

| Tool | Maps Generated | Resolution | Notes |
|------|---------------|------------|-------|
| **Meshy AI** | Albedo, Normal, Roughness, Metallic, AO | Up to 4K | Primarily for 3D model texturing |
| **Scenario** | Albedo, Normal, Height, Metallic, Edge, AO | Up to 4K | Full game pipeline; PBR from prompt |
| **Adobe Substance 3D Sampler** | All standard PBR maps | Unlimited | "Text to Texture" (Firefly-powered); industry standard |
| **D5 Render** | Albedo, Roughness, Normal | — | AI PBR Material Snap; converts images to PBR sets |
| **Tripo AI** | Full PBR set | Up to 4K | End-to-end from text/image to PBR maps |
| **3D AI Studio** | Normal, Roughness, Height | — | Free web tool; [3daistudio.com](https://www.3daistudio.com/Tools/PBRMapGenerator) |
| **Texturly** | Full PBR maps | — | Guide-driven PBR generation |
| **GenPBR** | Full PBR maps | — | Free; web-based |

### CHORD (Ubisoft / SIGGRAPH Asia 2025)

- **Description:** Diffusion-based model from Ubisoft's LaForge lab, predicts full svBRDF map sets from a single RGB input: base color, normal, height, roughness, metalness
- **Training data:** MatSynth dataset (~5,700 PBR materials, open-source)
- **Integration:** Open-sourced with ComfyUI nodes — [Ubisoft blog post](https://www.ubisoft.com/en-us/studio/laforge/news/1i3YOvQX2iArLlScBPqBZs/generative-base-material-an-opensource-prototype-for-pbr-material-estimation-debuting-at-siggraph-asia-2025)
- **Significance:** First production-grade, open-source, end-to-end PBR generator from a major studio

### Adobe Substance 3D + Firefly

- **Text to Texture (Substance 3D Sampler):** Type a texture description; Firefly generates a photorealistic or stylized texture applied to 3D surfaces
- **Generative Background (Substance 3D Stager):** Scene background generation with lighting-matched compositing
- **Reference:** [Adobe GDC 2024 announcement](https://blog.adobe.com/en/publish/2024/03/18/adobe-announces-firefly-powered-features-substance-3d-apps)

### PBR Upscaling

- **PBRify_Remix** (Kim2091): [GitHub](https://github.com/Kim2091/PBRify_Remix) — Custom AI models to upscale textures and generate PBR maps from existing game textures
- **ESRGAN variants:** Widely used for upscaling texture maps while preserving material detail

---

## Sprite Sheet and Isometric Asset Generation

Isometric asset generation remains one of the harder problems — AI excels at single images but multi-angle consistency is challenging.

### Dedicated Sprite Sheet Tools

| Tool | Isometric Support | Key Features |
|------|-----------------|--------------|
| **PixelLab** | Yes (4 or 8 directions) | Pixel art specialist; multi-angle character views |
| **God Mode AI** | Yes (8 directions) | Walk/run/combat animations in all 8 directions; RPG/strategy focus |
| **Ludo.ai Sprite Generator** | Yes (isometric or side-scroll camera) | Industry-popular; 2D animation workflow |
| **Pixelcut** | Yes | Specify frame count + facing direction; rapid prototyping |
| **Rosebud AI** | Partial | Sprite sheet creation guide; tileset-aware |

### Workflow Approaches for Isometric

1. **Reference ControlNet:** Use depth or pose conditioning to enforce consistent 45° isometric viewing angle across all generated frames
2. **Multi-view generation:** Generate character in neutral pose, then use img2img with angle-conditioning for each direction
3. **ComfyUI spritesheet workflow:** [Generate Clean Spritesheets in ComfyUI - 2025 Guide](https://apatero.com/blog/generate-clean-spritesheets-comfyui-guide-2025)
4. **PixelLab API:** Supports directional sprite generation programmatically

### Current Limitations

- No single tool reliably produces a full, frame-consistent sprite sheet from one prompt
- Character consistency across frames still requires ControlNet pose conditioning + LoRA
- Best results: Generate a "character sheet" reference, then use img2img + ControlNet for individual animation frames

---

## Style Consistency and ControlNet

### ControlNet Overview

ControlNet conditions the diffusion process on additional spatial signals (edges, depth, poses), enabling structural consistency without losing stylistic freedom.

**Key ControlNet types for game assets:**

| Type | Use Case | Accuracy (2025 benchmarks) |
|------|----------|---------------------------|
| **Canny** | Maintain silhouettes/outlines across variations | 94.2% structural accuracy |
| **Depth** | Enforce 3D spatial layout / isometric angle | 91.8% spatial consistency |
| **OpenPose** | Character pose matching | 88.5% pose matching |
| **Lineart** | Sketch to colored asset | — |
| **Tile** | Maintain detail during upscaling | — |

- **Cost reduction:** 40% lower generation cost when using ControlNet guidance vs. unguided iteration
- **Community models:** Over 2,400 custom ControlNet models as of July 2025 (Civitai + HuggingFace)
- **Reference:** [Creating consistent gaming assets with ControlNet Canny - Runware](https://runware.ai/blog/creating-consistent-gaming-assets-with-controlnet-canny)

### ControlNet Union (2025)

- **Z-Image-Turbo-Fun-Controlnet-Union:** Single ControlNet model handling multiple conditioning types — reduces model-switching overhead in complex workflows
- **Reference:** [Z-Image Blog](https://zimage.net/blog/z-image-turbo-fun-controlnet-union)

### Style-Aligned Generation

- **Style Aligned (SD technique):** Forces attention sharing across a batch to maintain consistent style without per-image conditioning
- **Reference ControlNet:** Feeds a style reference image as a soft conditioning signal
- **Guide:** [How to generate consistent style - Stable Diffusion Art](https://stable-diffusion-art.com/consistent-style/)

### SDXL LoRA for Style Lock

- **Mechanism:** Train a small (50–200 MB) LoRA adapter on 15–30 in-house art samples; activate it across all generation jobs
- **Effect:** All generated assets share the trained style characteristics
- **Training tool:** [Kohya SS](https://github.com/kohya-ss/sd-scripts)
- **Training time:** 15 min–2 hrs on a single RTX 3090 depending on dataset size and rank
- **Alternative:** Leonardo AI's Flux Elements Training for cloud-based style model training

---

## Concept Art to Asset Pipelines

### Typical 2025 Pipeline

```
Concept art (Midjourney / Leonardo / SD)
  → Cleanup / refinement (Photoshop, ControlNet inpainting)
  → Style normalization (LoRA/IP-Adapter conditioning)
  → PBR generation (Substance / Scenario / CHORD)
  → 3D model texturing (Meshy, Tripo AI)
  → Export to engine (Unity / Unreal / Godot)
```

### Key Pipeline Tools

- **Kaedim:** Converts 2D concept art into basic 3D meshes; good starting point for modelers
- **Meshy:** Text or image to fully textured 3D model with PBR maps; bulk generation supported
- **Scenario:** Full game studio platform — custom model training, Canvas editor, inpainting, style consistency across entire asset libraries; designed for 1000s of consistent outputs
- **[IXIEGaming - Game Art Pipeline Evolution 2025](https://www.ixiegaming.com/blog/from-sketch-to-screen-the-evolution-of-game-art-pipelines/):** Industry case study blog covering 2025 pipeline patterns

### Studio Examples

- **Riot Games:** AI for early ideation only; human artists refine and stylize final assets
- **General indie pattern:** AI generates strong first drafts → outsource partners refine → art director curates

---

## Color Palette Enforcement

Maintaining a consistent color palette across generated assets is a known challenge in AI generation.

### Techniques

1. **Reference image conditioning (IP-Adapter):** Feed a palette swatch or reference asset as an image prompt to condition color range
2. **LoRA style training:** Train on assets with the desired palette — the LoRA learns the color relationships
3. **Leonardo AI style lock:** "Prompt + reference image" feature ensures palette continuity; used for character sets, armor sets, environments
4. **Post-processing quantization:** Generate at full color, then quantize to target palette (Aseprite, Photoshop indexed color). Works well for pixel-art palettes
5. **Prompt engineering:** Explicitly name palette colors ("warm ochres, deep navy, rust red") or reference artistic styles with known palettes ("NES palette," "PICO-8 colors")
6. **Scenario's Canvas:** Allows color-guided iteration on batches of assets

### Tools with Explicit Palette Support

- **PixelLab:** Designed for pixel art; supports palette-constrained generation
- **Aseprite (post-process):** Index color mode reduces full-color AI output to any target palette
- **ComfyUI + palette nodes:** Custom nodes exist for palette extraction and enforcement from reference images

---

## Batch Generation and API Access

### APIs Available

| Platform | API Type | Batch Support | Notes |
|----------|----------|---------------|-------|
| **Stable Diffusion (AUTOMATIC1111)** | Local REST API | Yes (batch_size, batch_count) | Self-hosted; full control |
| **ComfyUI** | Local REST + WebSocket | Yes; CSV-driven | Scriptable; custom workflow JSONs |
| **Flux (BFL)** | Cloud REST API | Production scale | [bfl.ai](https://bfl.ai); handles batch workloads |
| **Replicate** | Cloud REST API | Async + webhook | Hosts SD, Flux, many others |
| **DALL-E 3 (OpenAI)** | REST API | Async queuing | Rate-limited; no seamless or ControlNet |
| **Scenario** | REST API | Yes; team/library scale | Purpose-built for batch game assets |
| **Leonardo AI** | REST API | Yes | Batch job submission |
| **Meshy** | REST API | 50+ tasks simultaneously | Best for 3D texture batches |

### ComfyUI Batch Automation

- **CSV-driven prompts:** Feed a CSV of prompt variations; generate hundreds automatically
- **API mode:** ComfyUI exposes a REST API; workflows can be triggered programmatically
- **Performance (Nov 2025):** Pinned memory enabled by default for NVIDIA/AMD — 30% faster batch processing
- **Cost reduction:** Reported 90% cost reduction vs. traditional art pipelines for bulk asset generation
- **Reference:** [ComfyUI Automation Guide 2025 - Apatero](https://apatero.com/blog/automate-images-videos-comfyui-workflow-guide-2025)
- **CHORD + ComfyUI:** End-to-end pipeline from prompt → texture → PBR upscale → DCC export

---

## Resolution, Quality, and Upscaling

### Native Generation Resolutions

| Model | Native Max Resolution |
|-------|----------------------|
| SD 1.5 | 512x512 (optimal), up to 768x768 |
| SDXL | 1024x1024 (optimal) |
| FLUX.1 | 1024x1024 |
| DALL-E 3 | 1792x1024 max |
| Midjourney V7 | ~1792x1792 |

### Upscaling to Game Resolution

Most game-ready textures need 1K–4K. Workflow: generate at base resolution, upscale with specialized models.

**Upscalers:**
- **ESRGAN / Real-ESRGAN:** Best general-purpose; excellent for preserving sharp material detail
- **SeedVR2:** Used with Z-Image Turbo for 4K generation (1024 → 4096 px)
- **Tile ControlNet + HiRes Fix:** Generate at 1K, upscale to 4K with Tile ControlNet maintaining fine details
- **AI Upscaling Database:** [OpenModelDB](https://openmodeldb.info/?t=game-textures) — community-curated upscaling models for game textures
- **Deep Image AI:** [deep-image.ai](https://deep-image.ai/blog/upscale-your-games-textures-with-deep-image-ai/) — dedicated game texture upscaling service

**Key tip for PBR upscaling:** Normal maps and roughness maps need different upscaling settings than albedo — use dedicated PBR-aware upscalers (PBRify_Remix) or upscale channels separately.

---

## Specialized Game Texture / Sprite Tools

### Game-Focused Generators

| Tool | Specialty | API | PBR | Cost |
|------|-----------|-----|-----|------|
| **[Scenario.com](https://www.scenario.com)** | Game asset consistency at scale | Yes | Yes | Freemium |
| **[Leonardo AI](https://leonardo.ai)** | Custom model training, style consistency | Yes | Partial | Freemium |
| **[PixelLab](https://www.pixellab.ai/)** | Pixel art, directional sprites | Yes | No | Freemium |
| **[Ludo.ai](https://ludo.ai/features/sprite-generator)** | Sprite + animation for 2D games | No | No | Subscription |
| **[God Mode AI](https://www.godmodeai.co/)** | 8-direction animated sprites | No | No | Freemium |
| **[Rosebud AI](https://lab.rosebud.ai)** | Sprite sheets, tileset generation | No | No | Freemium |
| **[WithPoly](https://deepgram.com/ai-apps/poly)** | PBR texture from prompt, 8K | No | Yes | Free |
| **[GenPBR](https://genpbr.com/)** | Free PBR map generation | No | Yes | Free |
| **[3D AI Studio PBR](https://www.3daistudio.com/Tools/PBRMapGenerator)** | Free PBR map converter | No | Yes | Free |

### Dream Textures (Blender Plugin)

- **Repo:** [GitHub - carson-katri/dream-textures](https://github.com/carson-katri/dream-textures)
- Runs Stable Diffusion inside Blender; generates tiling textures applied directly to 3D models
- Useful for the planet generator project since Blender is likely in the pipeline

---

## Planet and Space Texture Generation

This section is most directly relevant to a 3D planet generator project.

### AI Tools for Planet Textures

- **[CGDream.ai Planet Generator](https://cgdream.ai/features/ai-planet-generator):** Text-to-planet image; atmospheric effects, alien terrains, consistent world elements
- **[OpenArt Planet Generator](https://openart.ai/generator/planet):** Customizable size, color, and surface texture
- **[Neural.love](https://neural.love/ai-art-generator):** Can generate planet texture maps (habitable planet texture maps shown in examples)
- **[PlanetTexGen (GitHub)](https://github.com/SevenSpheres/PlanetTexGen):** Open-source random generator for terrestrial planet texture maps
- **[ReelMind AI Planet Generator](https://reelmind.ai/blog/ai-image-generator-for-sci-fi-planets):** Sci-fi planet generation with multi-source fusion of astrophysics data and artistic styles

### Capabilities of 2025 Planet Generators

- Multi-source fusion: blends real exoplanet data with user-defined artistic style
- Dynamic terrain synthesis: infers realistic erosion patterns, crater distributions, weather systems
- Atmospheric effect generation: cloud layers, limb glow, atmospheric haze
- Style variants: realistic photorealistic, stylized game art, cartographic/map style

### Approach for Game Texture Maps

For a 3D planet generator needing UV-mapped surface textures:

1. **Generate equirectangular texture maps** using SD with "equirectangular planet texture, satellite view" prompts
2. **Use ControlNet Depth** to enforce planet curvature/topology
3. **Apply tiling carefully:** Planet textures wrap around a sphere — edge seams appear at longitude 0/360; use spherical UV unwrap and generate with tiling disabled but plan for seam post-processing
4. **PBR layers:** Generate albedo map first, then derive normal and roughness maps (CHORD or Substance Sampler)
5. **Biome masking:** Generate separate biome textures (ocean, desert, forest, ice) and composite using masks driven by procedural noise

---

## Open Source and Self-Hosted Options

### Key Self-Hosted Stack

- **AUTOMATIC1111 WebUI:** Most popular SD interface; tiling, inpainting, ControlNet, LoRA, API mode
- **ComfyUI:** Node-based; best for automation and batch pipelines; REST API; largest custom node ecosystem
- **InvokeAI:** Polished UI with canvas, good for inpainting workflows
- **Fooocus:** Simplified UI for quality-focused generation

### Recommended Local Pipeline Stack

```
ComfyUI (orchestration + batch API)
  + FLUX.1 schnell / SDXL checkpoint
  + ControlNet (Canny + Depth + Tile)
  + CHORD ComfyUI nodes (PBR generation)
  + ESRGAN / Real-ESRGAN (upscaling)
  + Custom game-style LoRA (15-30 training images)
```

Hardware requirements: RTX 3090 / 4090 (24 GB VRAM) for comfortable 4K batch generation. Minimum: RTX 3080 (10 GB) for 1K generation with tiling/upscale.

---

## Tool Comparison Summary

| Criterion | Stable Diffusion + ComfyUI | Flux BFL API | DALL-E 3 | Midjourney V7 | Leonardo AI | Scenario |
|-----------|---------------------------|-------------|----------|--------------|------------|---------|
| Style consistency | Excellent (LoRA + ControlNet) | Good | Poor | Good (sref) | Excellent | Excellent |
| Batch/API automation | Excellent | Excellent | Good | Poor | Good | Good |
| PBR generation | Good (CHORD nodes) | Partial | No | No | Partial | Yes |
| Seamless tiling | Excellent | Partial | No | No | Partial | Yes |
| Isometric sprites | Good (with workflow) | Partial | Poor | Poor | Good | Good |
| Cost (scale) | Very low (self-hosted) | Pay-per-use | Pay-per-use | Subscription | Subscription | Subscription |
| Setup complexity | High | Low | Very low | Very low | Low | Low |
| Customization | Maximum | Moderate | Minimal | Moderate | High | High |

---

## Recommendations for a 3D Planet Generator Pipeline

Given the likely needs of a 3D planet generator (procedural planet surfaces, biome textures, space art):

### Short-term / Prototyping

1. **Use Leonardo AI or Scenario** for rapid concept exploration — easy to maintain style across biome variants
2. **Midjourney V7** for high-quality concept art and stylistic direction setting
3. **WithPoly / GenPBR** for free, quick PBR map generation from concept images

### Production Pipeline

1. **ComfyUI + FLUX.1 schnell** as the core generation engine (Apache 2.0 license, good quality)
2. **CHORD ComfyUI nodes** for converting generated albedo maps to full PBR sets
3. **Custom LoRA** trained on reference planet art to lock the visual style
4. **ControlNet Depth** for enforcing terrain topology consistency
5. **Real-ESRGAN / Tile ControlNet** for upscaling textures to 2K/4K game-ready resolution
6. **Tiled Diffusion (CVPR 2025)** for any seamlessly tileable surface texture requirements
7. **Dream Textures (Blender plugin)** if using Blender in the pipeline — generates textures directly on 3D planet surfaces

### Key APIs for Automation

- **Replicate API:** Unified access to FLUX, SDXL, ControlNet, upscalers — good for serverless generation
- **BFL API:** Direct access to latest FLUX models with production-grade scaling
- **Scenario REST API:** If team prefers managed service with game-asset-specific features

---

## Sources

- [Tiled Diffusion - CVPR 2025](https://madaror.github.io/tiled-diffusion.github.io/)
- [GitHub - madaror/tiled-diffusion](https://github.com/madaror/tiled-diffusion)
- [Stable Diffusion Tiling Guide - Aiarty](https://www.aiarty.com/stable-diffusion-guide/stable-diffusion-tiling.htm)
- [How to Make Seamless Textures with Stable Diffusion - Next Diffusion](https://www.nextdiffusion.ai/tutorials/how-to-make-seamless-textures-with-ai-stable-diffusion)
- [GitHub - camenduru/seamless](https://github.com/camenduru/seamless)
- [material-diffusion-sdxl - AI Models](https://www.aimodels.fyi/models/replicate/material-diffusion-sdxl-pwntus)
- [Generating 4K PBR Textures Using Stable Diffusion XL - Casey Primozic](https://cprimozic.net/notes/posts/generating-textures-for-3d-using-stable-diffusion/)
- [GitHub - carson-katri/dream-textures](https://github.com/carson-katri/dream-textures)
- [Generating Tilesets with Stable Diffusion - BorisTheBrave.Com](https://www.boristhebrave.com/2025/02/04/generating-tilesets-with-stable-diffusion/)
- [PixelLab - AI Generator for Pixel Art Game Assets](https://www.pixellab.ai/)
- [God Mode AI Sprite Generator](https://www.godmodeai.co/)
- [Ludo.ai Sprite Generator](https://ludo.ai/features/sprite-generator)
- [Rosebud AI - How to Create a Sprite Sheet with AI](https://lab.rosebud.ai/blog/how-to-create-a-sprite-sheet-with-ai)
- [Pixelcut AI Isometric Sprite Sheet Generator](https://www.pixelcut.ai/create/isometric-sprite-sheet-generator)
- [Creating consistent gaming assets with ControlNet Canny - Runware](https://runware.ai/blog/creating-consistent-gaming-assets-with-controlnet-canny)
- [ControlNet Guide - Stable Diffusion Art](https://stable-diffusion-art.com/controlnet/)
- [How to generate consistent style - Stable Diffusion Art](https://stable-diffusion-art.com/consistent-style/)
- [From Sketch to Screen: Game Art Pipelines 2025 - IXIEGaming](https://www.ixiegaming.com/blog/from-sketch-to-screen-the-evolution-of-game-art-pipelines/)
- [Image to Image ControlNet 2025 - Cursor IDE Blog](https://www.cursor-ide.com/blog/image-to-image-controlnet-guide)
- [Scenario AI Texture Generation - Scenario Blog](https://www.scenario.com/blog/ai-texture-generation)
- [Scenario AI Review 2025 - AIRyzing](https://airyzing.com/scenario-ai-review/)
- [Free PBR Texture Generators 2025 - Tripo3D](https://www.tripo3d.ai/content/en/use-case/the-best-pbr-texture-generator)
- [Free AI PBR Map Generator - 3D AI Studio](https://www.3daistudio.com/Tools/PBRMapGenerator)
- [GenPBR - Free PBR Texture Generator](https://genpbr.com/)
- [GitHub - Kim2091/PBRify_Remix](https://github.com/Kim2091/PBRify_Remix)
- [CHORD - Ubisoft LaForge / SIGGRAPH Asia 2025](https://www.ubisoft.com/en-us/studio/laforge/news/1i3YOvQX2iArLlScBPqBZs/generative-base-material-an-opensource-prototype-for-pbr-material-estimation-debuting-at-siggraph-asia-2025)
- [Ubisoft CHORD ComfyUI Nodes - Comfy Blog](https://blog.comfy.org/p/ubisoft-open-sources-the-chord-model)
- [Black Forest Labs - FLUX](https://bfl.ai/)
- [FLUX.2 - Next Generation](https://bfl.ai/models/flux-2)
- [FLUX on Replicate](https://replicate.com/collections/flux)
- [DALL-E 3 API - OpenAI](https://platform.openai.com/docs/models/dall-e-3)
- [Midjourney Style Reference](https://docs.midjourney.com/hc/en-us/articles/32180011136653-Style-Reference)
- [Midjourney V7 Omni Reference - TitanXT](https://www.titanxt.io/post/midjourney-v7s-omni-reference-use-any-image-to-guide-your-ai-art)
- [Leonardo AI for Game Assets - AAA Game Art Studio](https://aaagameartstudio.com/blog/leonardo-ai-image-generator)
- [Leonardo AI vs Midjourney 2025 - StarryAI](https://starryai.com/en/blog/midjourney-vs-leonardo-ai)
- [Adobe Firefly Substance 3D - Adobe Blog](https://blog.adobe.com/en/publish/2024/03/18/adobe-announces-firefly-powered-features-substance-3d-apps)
- [Meshy AI Texture Generator](https://www.meshy.ai/features/ai-texture-generator)
- [Meshy 5 Launch - NewsFileCorp](https://www.newsfilecorp.com/release/263875/Meshy-Launches-Meshy-5-Enhanced-Accuracy-Stability-and-Control-in-AIPowered-3D-Generation)
- [ComfyUI for Game Assets 2025 - Apatero](https://apatero.com/blog/comfyui-for-game-assets-creation-guide-2025)
- [ComfyUI Automation Guide 2025 - Apatero](https://apatero.com/blog/automate-images-videos-comfyui-workflow-guide-2025)
- [Generate Clean Spritesheets in ComfyUI 2025 - Apatero](https://apatero.com/blog/generate-clean-spritesheets-comfyui-guide-2025)
- [GitHub - AlexanderDzhoganov/ComfyTextures](https://github.com/AlexanderDzhoganov/ComfyTextures)
- [GitHub - mattwilliamson/comfyui-ai-gamedev](https://github.com/mattwilliamson/comfyui-ai-gamedev)
- [SDXL LoRA Fine-Tuning - MindStudio](https://www.mindstudio.ai/blog/what-is-sdxl-lora-custom-styles)
- [How to train SDXL LoRA - Stable Diffusion Art](https://stable-diffusion-art.com/train-lora-sdxl/)
- [Best AI Upscalers for Stable Diffusion 2025 - Segmind](https://blog.segmind.com/best-ai-upscalers-stable-diffusion/)
- [OpenModelDB Game Texture Upscalers](https://openmodeldb.info/?t=game-textures)
- [AI Image Generator for Sci-Fi Planets - ReelMind](https://reelmind.ai/blog/ai-image-generator-for-sci-fi-planets)
- [GitHub - SevenSpheres/PlanetTexGen](https://github.com/SevenSpheres/PlanetTexGen)
- [Best AI Terrain Builders 2025 - Tripo3D](https://www.tripo3d.ai/content/en/use-case/the-best-ai-terrain-builder)
- [AI Tools for Game Development 2025 - Shadhin Lab](https://shadhinlab.com/ai-tools-for-game-development/)
- [How Game Dev Companies Are Using AI 2025 - StudioKrew](https://studiokrew.com/blog/ai-generated-game-assets-2025/)
- [AI Art for Game Developers 2025 - Apatero](https://apatero.com/blog/ai-art-game-developers-complete-guide-2025)
