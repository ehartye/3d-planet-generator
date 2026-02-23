"""Structure-specific post-processing with grid snap alignment.

Structures must snap their bounding box to a configurable grid size
(default 2m) for proper placement on the Unreal Engine tile grid.
"""
from __future__ import annotations

import math
from pathlib import Path

from planetgen.postprocess.flora_postprocess import (
    PostProcessPipeline,
    PostProcessStep,
    build_collision_script,
    build_decimate_script,
    build_export_script,
    build_lod_script,
)


def snap_to_grid(value: float, grid_size: float = 2.0) -> float:
    """Round *value* up to the nearest *grid_size* multiple.

    Examples
    --------
    >>> snap_to_grid(3.5, 2.0)
    4.0
    >>> snap_to_grid(4.0, 2.0)
    4.0
    >>> snap_to_grid(0.5, 2.0)
    2.0
    """
    return math.ceil(value / grid_size) * grid_size


def build_grid_snap_script(
    input_path: str,
    output_path: str,
    grid_size: float = 2.0,
) -> str:
    """Generate a Blender Python script that snaps mesh dimensions to a grid.

    The script:
    1. Imports the mesh from *input_path*.
    2. Calculates bounding-box dimensions.
    3. Rounds each dimension UP to the nearest *grid_size* multiple.
    4. Scales the mesh uniformly so its largest dimension matches the
       grid-snapped value.
    5. Applies transforms and sets the origin to geometry center-bottom.
    6. Exports the result to *output_path*.
    """
    return f'''import bpy
import math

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
dim_x = max(xs) - min(xs)
dim_y = max(ys) - min(ys)
dim_z = max(zs) - min(zs)

# Grid snap parameters
grid_size = {grid_size}

# Round each dimension UP to the nearest grid_size multiple
snap_x = math.ceil(dim_x / grid_size) * grid_size
snap_y = math.ceil(dim_y / grid_size) * grid_size
snap_z = math.ceil(dim_z / grid_size) * grid_size

# Find the largest original dimension and its snapped counterpart
max_dim = max(dim_x, dim_y, dim_z)
if max_dim > 0:
    if dim_x == max_dim:
        snapped_max = snap_x
    elif dim_y == max_dim:
        snapped_max = snap_y
    else:
        snapped_max = snap_z

    # Scale uniformly so the largest dimension matches the snapped value
    scale_factor = snapped_max / max_dim
    obj.scale = (obj.scale[0] * scale_factor,
                 obj.scale[1] * scale_factor,
                 obj.scale[2] * scale_factor)

# Apply transforms
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

# Set origin to geometry center bottom
bpy.ops.object.origin_set(type='ORIGIN_GEOMETRY', center='BOUNDS')

# Export result
bpy.ops.export_scene.gltf(filepath="{output_path}", export_format='GLB')
print(f"Grid-snapped to {{grid_size}}m grid: {{snap_x}} x {{snap_y}} x {{snap_z}}")
'''


class StructurePostProcessor:
    """Builds post-processing pipelines for structure assets.

    Unlike flora, structures require an initial grid-snap step so that
    their bounding box aligns with the Unreal Engine placement grid.
    """

    def __init__(
        self,
        target_lod0: int = 15000,
        target_lod1: int = 7500,
        grid_size: float = 2.0,
    ):
        self.target_lod0 = target_lod0
        self.target_lod1 = target_lod1
        self.grid_size = grid_size

    def build_pipeline(
        self,
        input_path: str,
        output_dir: str,
        asset_name: str,
    ) -> PostProcessPipeline:
        """Build the full post-processing pipeline for a structure asset."""
        out = Path(output_dir)
        steps: list[PostProcessStep] = []

        # Step 1: Grid snap
        grid_snap_out = str(out / f"{asset_name}_gridsnap.glb")
        steps.append(PostProcessStep(
            name="grid_snap",
            description=f"Snap bounding box to {self.grid_size}m grid",
            script_content=build_grid_snap_script(
                input_path, grid_snap_out, self.grid_size,
            ),
            input_path=input_path,
            output_path=grid_snap_out,
        ))

        # Step 2: Decimate to LOD0 target
        decimate_out = str(out / f"{asset_name}_retopo.glb")
        steps.append(PostProcessStep(
            name="decimate",
            description=f"Decimate to {self.target_lod0} faces",
            script_content=build_decimate_script(
                grid_snap_out, decimate_out, self.target_lod0,
            ),
            input_path=grid_snap_out,
            output_path=decimate_out,
        ))

        # Step 3: LOD chain
        lod_ratios = [1.0, self.target_lod1 / self.target_lod0]
        lod_dir = str(out / "lods")
        steps.append(PostProcessStep(
            name="lod_chain",
            description="Generate LOD chain",
            script_content=build_lod_script(
                decimate_out, lod_dir, lod_ratios,
            ),
            input_path=decimate_out,
            output_path=lod_dir,
        ))

        # Step 4: Collision mesh
        collision_out = str(out / f"{asset_name}_collision.glb")
        steps.append(PostProcessStep(
            name="collision",
            description="Generate convex hull collision mesh",
            script_content=build_collision_script(
                decimate_out, collision_out,
            ),
            input_path=decimate_out,
            output_path=collision_out,
        ))

        # Step 5: Final FBX export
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
