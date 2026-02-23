from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class PostProcessStep:
    """A single post-processing step to run in Blender headless."""
    name: str
    description: str
    script_content: str
    blender_args: list[str] = field(default_factory=list)
    input_path: str = ""
    output_path: str = ""


@dataclass
class PostProcessPipeline:
    """Ordered sequence of post-processing steps."""
    steps: list[PostProcessStep] = field(default_factory=list)
    asset_name: str = ""

    def get_blender_commands(
        self, blender_path: str = "blender"
    ) -> list[list[str]]:
        """Generate Blender CLI commands for each step."""
        commands = []
        for step in self.steps:
            script_path = f"/tmp/blender_scripts/{self.asset_name}_{step.name}.py"
            cmd = [
                blender_path,
                "--background",
                "--python", script_path,
            ] + step.blender_args
            commands.append(cmd)
        return commands


def build_decimate_script(
    input_path: str,
    output_path: str,
    target_faces: int,
) -> str:
    """Generate Blender Python script for mesh decimation."""
    return f'''import bpy

# Clear scene
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete()

# Import mesh
bpy.ops.import_scene.gltf(filepath="{input_path}")

# Select imported object
obj = [o for o in bpy.context.scene.objects if o.type == 'MESH'][0]
bpy.context.view_layer.objects.active = obj
obj.select_set(True)

# Add decimate modifier
current_faces = len(obj.data.polygons)
if current_faces > {target_faces}:
    mod = obj.modifiers.new(name="DECIMATE", type='DECIMATE')
    mod.ratio = {target_faces} / current_faces
    bpy.ops.object.modifier_apply(modifier="DECIMATE")

# Export
bpy.ops.export_scene.gltf(filepath="{output_path}", export_format='GLB')
print(f"Decimated from {{current_faces}} to {{len(obj.data.polygons)}} faces")
'''


def build_lod_script(
    input_path: str,
    output_dir: str,
    lod_ratios: list[float] | None = None,
) -> str:
    """Generate Blender Python script for LOD chain generation."""
    lod_ratios = lod_ratios or [1.0, 0.5, 0.25]
    ratios_str = ", ".join(str(r) for r in lod_ratios)

    return f'''import bpy
import os

# Clear scene
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete()

# Import mesh
bpy.ops.import_scene.gltf(filepath="{input_path}")

obj = [o for o in bpy.context.scene.objects if o.type == 'MESH'][0]
base_faces = len(obj.data.polygons)

lod_ratios = [{ratios_str}]
output_dir = "{output_dir}"
os.makedirs(output_dir, exist_ok=True)

for i, ratio in enumerate(lod_ratios):
    # Duplicate for each LOD
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.duplicate()
    lod_obj = bpy.context.active_object
    lod_obj.name = f"LOD{{i}}"

    if ratio < 1.0:
        mod = lod_obj.modifiers.new(name="DECIMATE", type='DECIMATE')
        mod.ratio = ratio
        bpy.ops.object.modifier_apply(modifier="DECIMATE")

    # Export this LOD
    bpy.ops.object.select_all(action='DESELECT')
    lod_obj.select_set(True)
    out_path = os.path.join(output_dir, f"lod{{i}}.glb")
    bpy.ops.export_scene.gltf(filepath=out_path, export_format='GLB', use_selection=True)
    print(f"LOD{{i}}: {{len(lod_obj.data.polygons)}} faces (ratio={{ratio}})")

    # Remove duplicate
    bpy.data.objects.remove(lod_obj)
'''


def build_collision_script(
    input_path: str,
    output_path: str,
    method: str = "convex_hull",
) -> str:
    """Generate Blender Python script for collision mesh generation."""
    return f'''import bpy
import bmesh

# Clear scene
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete()

# Import mesh
bpy.ops.import_scene.gltf(filepath="{input_path}")

obj = [o for o in bpy.context.scene.objects if o.type == 'MESH'][0]
bpy.context.view_layer.objects.active = obj
obj.select_set(True)

# Create convex hull collision mesh
bpy.ops.object.duplicate()
collision_obj = bpy.context.active_object
collision_obj.name = "UCX_collision"

# Apply convex hull
bm = bmesh.new()
bm.from_mesh(collision_obj.data)
result = bmesh.ops.convex_hull(bm, input=bm.verts)
bm.to_mesh(collision_obj.data)
bm.free()

# Export collision mesh
bpy.ops.object.select_all(action='DESELECT')
collision_obj.select_set(True)
bpy.ops.export_scene.gltf(filepath="{output_path}", export_format='GLB', use_selection=True)
print(f"Collision mesh: {{len(collision_obj.data.polygons)}} faces (method={method})")
'''


def build_export_script(
    input_path: str,
    output_path: str,
    apply_transforms: bool = True,
    center_pivot: bool = True,
) -> str:
    """Generate Blender Python script for final FBX export."""
    transform_code = ""
    if apply_transforms:
        transform_code = "bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)"

    pivot_code = ""
    if center_pivot:
        pivot_code = "bpy.ops.object.origin_set(type='ORIGIN_CENTER_OF_VOLUME', center='MEDIAN')"

    return f'''import bpy

# Clear scene
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete()

# Import mesh
bpy.ops.import_scene.gltf(filepath="{input_path}")

obj = [o for o in bpy.context.scene.objects if o.type == 'MESH'][0]
bpy.context.view_layer.objects.active = obj
obj.select_set(True)

# Apply transforms
{transform_code}

# Center pivot at bottom
{pivot_code}

# Export as FBX
bpy.ops.export_scene.fbx(
    filepath="{output_path}",
    use_selection=True,
    apply_scale_options='FBX_SCALE_ALL',
    path_mode='COPY',
    embed_textures=True,
)
print(f"Exported to {output_path}")
'''


class FloraPostProcessor:
    """Builds post-processing pipelines for flora assets."""

    def __init__(
        self,
        asset_class: str = "flora_complex",
        target_lod0: int = 8000,
        target_lod1: int = 4000,
        target_lod2: int | None = None,
    ):
        self.asset_class = asset_class
        self.target_lod0 = target_lod0
        self.target_lod1 = target_lod1
        self.target_lod2 = target_lod2

    def build_pipeline(
        self,
        input_path: str,
        output_dir: str,
        asset_name: str,
    ) -> PostProcessPipeline:
        """Build the full post-processing pipeline for a flora asset."""
        out = Path(output_dir)
        steps = []

        # Step 1: Decimate to LOD0 target
        decimate_out = str(out / f"{asset_name}_retopo.glb")
        steps.append(PostProcessStep(
            name="decimate",
            description=f"Decimate to {self.target_lod0} faces",
            script_content=build_decimate_script(input_path, decimate_out, self.target_lod0),
            input_path=input_path,
            output_path=decimate_out,
        ))

        # Step 2: Generate LOD chain
        lod_ratios = [1.0, self.target_lod1 / self.target_lod0]
        if self.target_lod2:
            lod_ratios.append(self.target_lod2 / self.target_lod0)
        lod_dir = str(out / "lods")
        steps.append(PostProcessStep(
            name="lod_chain",
            description="Generate LOD chain",
            script_content=build_lod_script(decimate_out, lod_dir, lod_ratios),
            input_path=decimate_out,
            output_path=lod_dir,
        ))

        # Step 3: Generate collision mesh
        collision_out = str(out / f"{asset_name}_collision.glb")
        steps.append(PostProcessStep(
            name="collision",
            description="Generate convex hull collision mesh",
            script_content=build_collision_script(decimate_out, collision_out),
            input_path=decimate_out,
            output_path=collision_out,
        ))

        # Step 4: Final FBX export
        fbx_out = str(out / f"{asset_name}.fbx")
        steps.append(PostProcessStep(
            name="export",
            description="Export final FBX with transforms applied",
            script_content=build_export_script(decimate_out, fbx_out),
            input_path=decimate_out,
            output_path=fbx_out,
        ))

        return PostProcessPipeline(steps=steps, asset_name=asset_name)
