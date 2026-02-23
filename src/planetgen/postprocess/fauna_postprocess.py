"""Fauna-specific post-processing with capsule collision and 3-level LOD chain.

Fauna assets require higher poly budgets than flora/structures and use
capsule collision shapes (cylinder + hemisphere caps) instead of convex
hulls for more natural character collision volumes.
"""
from __future__ import annotations

from pathlib import Path

from planetgen.postprocess.flora_postprocess import (
    PostProcessPipeline,
    PostProcessStep,
    build_decimate_script,
    build_export_script,
    build_lod_script,
)


def build_capsule_collision_script(
    input_path: str,
    output_path: str,
) -> str:
    """Generate a Blender Python script that creates a capsule collision mesh.

    The script:
    1. Imports the mesh from *input_path*.
    2. Calculates bounding-box dimensions (height, width, depth).
    3. Creates a capsule shape: cylinder body with hemisphere caps at
       top and bottom.
    4. Names the collision mesh ``UCX_capsule_collision``.
    5. Exports the capsule to *output_path*.
    """
    return f'''import bpy

# Clear scene
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete()

# Import mesh
bpy.ops.import_scene.gltf(filepath="{input_path}")

# Select imported mesh object
obj = [o for o in bpy.context.scene.objects if o.type == 'MESH'][0]
bpy.context.view_layer.objects.active = obj
obj.select_set(True)

# Calculate bounding box dimensions
bbox = obj.bound_box
xs = [v[0] for v in bbox]
ys = [v[1] for v in bbox]
zs = [v[2] for v in bbox]
min_x, max_x = min(xs), max(xs)
min_y, max_y = min(ys), max(ys)
min_z, max_z = min(zs), max(zs)
width = max_x - min_x
depth = max_y - min_y
height = max_z - min_z

# Capsule parameters
radius = max(width, depth) / 2.0
cylinder_height = max(height - 2.0 * radius, 0.0)
center_x = (min_x + max_x) / 2.0
center_y = (min_y + max_y) / 2.0
center_z = (min_z + max_z) / 2.0

# Deselect all before creating capsule geometry
bpy.ops.object.select_all(action='DESELECT')

# Create cylinder body
bpy.ops.mesh.primitive_cylinder_add(
    radius=radius,
    depth=cylinder_height,
    location=(center_x, center_y, center_z),
    vertices=16,
)
cylinder = bpy.context.active_object
cylinder.name = "UCX_capsule_collision_body"

# Create top hemisphere cap
bpy.ops.mesh.primitive_uv_sphere_add(
    radius=radius,
    location=(center_x, center_y, center_z + cylinder_height / 2.0),
    segments=16,
    ring_count=8,
)
top_cap = bpy.context.active_object
top_cap.name = "UCX_capsule_collision_top"

# Create bottom hemisphere cap
bpy.ops.mesh.primitive_uv_sphere_add(
    radius=radius,
    location=(center_x, center_y, center_z - cylinder_height / 2.0),
    segments=16,
    ring_count=8,
)
bottom_cap = bpy.context.active_object
bottom_cap.name = "UCX_capsule_collision_bottom"

# Join all capsule parts into one mesh
bpy.ops.object.select_all(action='DESELECT')
cylinder.select_set(True)
top_cap.select_set(True)
bottom_cap.select_set(True)
bpy.context.view_layer.objects.active = cylinder
bpy.ops.object.join()

# Rename the joined capsule collision mesh
capsule = bpy.context.active_object
capsule.name = "UCX_capsule_collision"

# Delete original imported mesh
bpy.ops.object.select_all(action='DESELECT')
obj.select_set(True)
bpy.ops.object.delete()

# Export capsule collision mesh
bpy.ops.object.select_all(action='DESELECT')
capsule.select_set(True)
bpy.ops.export_scene.gltf(filepath="{output_path}", export_format='GLB', use_selection=True)
print(f"Capsule collision: radius={{radius:.3f}}, height={{height:.3f}}")
'''


class FaunaPostProcessor:
    """Builds post-processing pipelines for fauna assets.

    Fauna differs from flora and structures in three key ways:

    * **Higher poly budgets** -- fauna models are more detailed (default
      LOD0 = 20 000 faces vs. 8 000 for flora).
    * **Three LOD levels** -- fauna always produces LOD0, LOD1 *and* LOD2
      as required by the design doc.
    * **Capsule collision** -- fauna uses a capsule (cylinder + hemisphere
      caps) instead of a convex hull for smoother character collision.
    """

    def __init__(
        self,
        target_lod0: int = 20000,
        target_lod1: int = 10000,
        target_lod2: int = 5000,
    ):
        self.target_lod0 = target_lod0
        self.target_lod1 = target_lod1
        self.target_lod2 = target_lod2

    def build_pipeline(
        self,
        input_path: str,
        output_dir: str,
        asset_name: str,
    ) -> PostProcessPipeline:
        """Build the full post-processing pipeline for a fauna asset."""
        out = Path(output_dir)
        steps: list[PostProcessStep] = []

        # Step 1: Decimate to LOD0 target
        decimate_out = str(out / f"{asset_name}_retopo.glb")
        steps.append(PostProcessStep(
            name="decimate",
            description=f"Decimate to {self.target_lod0} faces",
            script_content=build_decimate_script(
                input_path, decimate_out, self.target_lod0,
            ),
            input_path=input_path,
            output_path=decimate_out,
        ))

        # Step 2: LOD chain with 3 levels (fauna always requires LOD0-2)
        lod_ratios = [
            1.0,
            self.target_lod1 / self.target_lod0,
            self.target_lod2 / self.target_lod0,
        ]
        lod_dir = str(out / "lods")
        steps.append(PostProcessStep(
            name="lod_chain",
            description="Generate 3-level LOD chain",
            script_content=build_lod_script(
                decimate_out, lod_dir, lod_ratios,
            ),
            input_path=decimate_out,
            output_path=lod_dir,
        ))

        # Step 3: Capsule collision (NOT convex hull)
        collision_out = str(out / f"{asset_name}_capsule.glb")
        steps.append(PostProcessStep(
            name="capsule_collision",
            description="Generate capsule collision mesh",
            script_content=build_capsule_collision_script(
                decimate_out, collision_out,
            ),
            input_path=decimate_out,
            output_path=collision_out,
        ))

        # Step 4: Final FBX export
        fbx_out = str(out / f"{asset_name}.fbx")
        steps.append(PostProcessStep(
            name="export",
            description="Export final FBX with transforms applied",
            script_content=build_export_script(
                decimate_out, fbx_out,
            ),
            input_path=decimate_out,
            output_path=fbx_out,
        ))

        return PostProcessPipeline(steps=steps, asset_name=asset_name)
