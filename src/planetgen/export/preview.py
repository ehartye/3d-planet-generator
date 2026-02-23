from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass
class CameraPreset:
    """Defines an orthographic camera configuration for preview rendering."""

    name: str
    location: tuple[float, float, float]
    rotation: tuple[float, float, float]  # radians
    ortho_scale: float = 10.0


CAMERA_PRESETS: dict[str, CameraPreset] = {
    "isometric": CameraPreset(
        name="isometric",
        location=(10, -10, 10),
        rotation=(0.9553, 0.0, 0.7854),  # ~55deg X, 0 Y, ~45deg Z
        ortho_scale=10.0,
    ),
    "top_down": CameraPreset(
        name="top_down",
        location=(0, 0, 15),
        rotation=(0.0, 0.0, 0.0),
        ortho_scale=12.0,
    ),
    "thumbnail": CameraPreset(
        name="thumbnail",
        location=(3, -3, 3),
        rotation=(0.9553, 0.0, 0.7854),
        ortho_scale=3.0,
    ),
}


def build_camera_setup_script(
    preset: CameraPreset,
    resolution_x: int = 1024,
    resolution_y: int = 1024,
) -> str:
    """Return a Blender Python script that sets up an orthographic camera.

    Parameters
    ----------
    preset:
        Camera preset defining location, rotation, and ortho_scale.
    resolution_x:
        Render resolution width in pixels.
    resolution_y:
        Render resolution height in pixels.
    """
    lx, ly, lz = preset.location
    rx, ry, rz = preset.rotation
    return f'''import bpy
import mathutils

# Create camera
cam_data = bpy.data.cameras.new(name="PreviewCamera")
cam_data.type = 'ORTHO'
cam_data.ortho_scale = {preset.ortho_scale}

cam_obj = bpy.data.objects.new("PreviewCamera", cam_data)
bpy.context.scene.collection.objects.link(cam_obj)

# Set camera location and rotation
cam_obj.location = ({lx}, {ly}, {lz})
cam_obj.rotation_euler = ({rx}, {ry}, {rz})

# Set as active camera
bpy.context.scene.camera = cam_obj

# Set render resolution
bpy.context.scene.render.resolution_x = {resolution_x}
bpy.context.scene.render.resolution_y = {resolution_y}
bpy.context.scene.render.resolution_percentage = 100
'''


def build_asset_thumbnail_script(
    input_path: str,
    output_path: str,
    resolution: int = 512,
) -> str:
    """Return a Blender Python script that renders a thumbnail for a single asset.

    The script clears the scene, imports the mesh (GLB/FBX), sets up a
    thumbnail camera with basic lighting, enables transparent background,
    and renders to the specified output PNG.

    Parameters
    ----------
    input_path:
        Path to the GLB or FBX mesh file.
    output_path:
        Path where the rendered PNG thumbnail will be saved.
    resolution:
        Square render resolution in pixels (default 512).
    """
    preset = CAMERA_PRESETS["thumbnail"]
    lx, ly, lz = preset.location
    rx, ry, rz = preset.rotation

    return f'''import bpy
import os

# Clear scene
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete()

# Delete leftover data
for block in bpy.data.meshes:
    bpy.data.meshes.remove(block)
for block in bpy.data.cameras:
    bpy.data.cameras.remove(block)
for block in bpy.data.lights:
    bpy.data.lights.remove(block)

# Import mesh
input_path = "{input_path}"
ext = os.path.splitext(input_path)[1].lower()
if ext in ('.glb', '.gltf'):
    bpy.ops.import_scene.gltf(filepath=input_path)
elif ext == '.fbx':
    bpy.ops.import_scene.fbx(filepath=input_path)

# Set up camera
cam_data = bpy.data.cameras.new(name="ThumbnailCamera")
cam_data.type = 'ORTHO'
cam_data.ortho_scale = {preset.ortho_scale}

cam_obj = bpy.data.objects.new("ThumbnailCamera", cam_data)
bpy.context.scene.collection.objects.link(cam_obj)
cam_obj.location = ({lx}, {ly}, {lz})
cam_obj.rotation_euler = ({rx}, {ry}, {rz})
bpy.context.scene.camera = cam_obj

# Add sun lamp
sun_data = bpy.data.lights.new(name="SunLight", type='SUN')
sun_data.energy = 3.0
sun_obj = bpy.data.objects.new("SunLight", sun_data)
bpy.context.scene.collection.objects.link(sun_obj)
sun_obj.rotation_euler = (0.7854, 0.0, 0.3927)

# Add ambient fill light
fill_data = bpy.data.lights.new(name="FillLight", type='SUN')
fill_data.energy = 1.0
fill_obj = bpy.data.objects.new("FillLight", fill_data)
bpy.context.scene.collection.objects.link(fill_obj)
fill_obj.rotation_euler = (-0.5, 0.5, -0.5)

# Set transparent background
bpy.context.scene.render.film_transparent = True
bpy.context.scene.render.image_settings.color_mode = 'RGBA'

# Set render resolution
bpy.context.scene.render.resolution_x = {resolution}
bpy.context.scene.render.resolution_y = {resolution}
bpy.context.scene.render.resolution_percentage = 100

# Render
bpy.context.scene.render.filepath = "{output_path}"
bpy.context.scene.render.image_settings.file_format = 'PNG'
bpy.ops.render.render(write_still=True)
print(f"Thumbnail rendered to {output_path}")
'''


def build_planet_overview_script(
    heightmap_path: str,
    biome_map_path: str,
    output_path: str,
    resolution: int = 1024,
) -> str:
    """Return a Blender Python script that renders a planet overview image.

    The script creates a subdivided plane, applies the heightmap as a
    displacement texture, colours vertices using the biome map, sets up
    an isometric camera, and renders the overview.

    Parameters
    ----------
    heightmap_path:
        Path to the 16-bit heightmap PNG.
    biome_map_path:
        Path to the biome classification map PNG.
    output_path:
        Path where the rendered overview PNG will be saved.
    resolution:
        Square render resolution in pixels (default 1024).
    """
    preset = CAMERA_PRESETS["isometric"]
    lx, ly, lz = preset.location
    rx, ry, rz = preset.rotation

    return f'''import bpy

# Clear scene
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete()

# Create subdivided plane for terrain
bpy.ops.mesh.primitive_plane_add(size=10, location=(0, 0, 0))
plane = bpy.context.active_object
plane.name = "TerrainPlane"

# Subdivide for displacement detail
bpy.ops.object.mode_set(mode='EDIT')
for _ in range(6):
    bpy.ops.mesh.subdivide()
bpy.ops.object.mode_set(mode='OBJECT')

# Apply heightmap as displacement
heightmap_path = "{heightmap_path}"
disp_mod = plane.modifiers.new(name="Displace", type='DISPLACE')
disp_tex = bpy.data.textures.new(name="HeightmapTex", type='IMAGE')
img = bpy.data.images.load(heightmap_path)
disp_tex.image = img
disp_mod.texture = disp_tex
disp_mod.strength = 2.0

# Set up material with biome map
biome_map_path = "{biome_map_path}"
mat = bpy.data.materials.new(name="BiomeMaterial")
mat.use_nodes = True
nodes = mat.node_tree.nodes
links = mat.node_tree.links
nodes.clear()

output_node = nodes.new(type='ShaderNodeOutputMaterial')
bsdf = nodes.new(type='ShaderNodeBsdfPrincipled')
tex_node = nodes.new(type='ShaderNodeTexImage')
tex_node.image = bpy.data.images.load(biome_map_path)

links.new(tex_node.outputs['Color'], bsdf.inputs['Base Color'])
links.new(bsdf.outputs['BSDF'], output_node.inputs['Surface'])
plane.data.materials.append(mat)

# Set up isometric camera
cam_data = bpy.data.cameras.new(name="OverviewCamera")
cam_data.type = 'ORTHO'
cam_data.ortho_scale = {preset.ortho_scale}

cam_obj = bpy.data.objects.new("OverviewCamera", cam_data)
bpy.context.scene.collection.objects.link(cam_obj)
cam_obj.location = ({lx}, {ly}, {lz})
cam_obj.rotation_euler = ({rx}, {ry}, {rz})
bpy.context.scene.camera = cam_obj

# Add lighting
sun_data = bpy.data.lights.new(name="Sun", type='SUN')
sun_data.energy = 3.0
sun_obj = bpy.data.objects.new("Sun", sun_data)
bpy.context.scene.collection.objects.link(sun_obj)
sun_obj.rotation_euler = (0.7854, 0.0, 0.3927)

# Set render settings
bpy.context.scene.render.resolution_x = {resolution}
bpy.context.scene.render.resolution_y = {resolution}
bpy.context.scene.render.resolution_percentage = 100

# Render
bpy.context.scene.render.filepath = "{output_path}"
bpy.context.scene.render.image_settings.file_format = 'PNG'
bpy.ops.render.render(write_still=True)
print(f"Planet overview rendered to {output_path}")
'''


class PreviewGenerator:
    """Builds Blender CLI commands and scripts for rendering preview images."""

    def __init__(self, blender_path: str = "blender"):
        self.blender_path = blender_path

    def get_thumbnail_commands(
        self,
        asset_paths: list[str],
        output_dir: str,
    ) -> list[list[str]]:
        """Return a list of Blender CLI commands for rendering asset thumbnails.

        One command is generated per asset.  Each command runs Blender in
        headless mode, executing a generated Python script.

        Parameters
        ----------
        asset_paths:
            Paths to the 3D asset files (GLB/FBX).
        output_dir:
            Directory where thumbnail PNGs will be written.
        """
        commands: list[list[str]] = []
        for asset_path in asset_paths:
            stem = Path(asset_path).stem
            output_path = str(Path(output_dir) / f"{stem}_thumb.png")
            script_content = build_asset_thumbnail_script(asset_path, output_path)
            script_path = f"/tmp/blender_scripts/thumb_{stem}.py"
            commands.append([
                self.blender_path,
                "--background",
                "--python", script_path,
            ])
        return commands

    def get_overview_command(
        self,
        heightmap_path: str,
        biome_map_path: str,
        output_path: str,
    ) -> list[str]:
        """Return a single Blender CLI command for rendering the planet overview.

        Parameters
        ----------
        heightmap_path:
            Path to the heightmap PNG.
        biome_map_path:
            Path to the biome map PNG.
        output_path:
            Path where the rendered overview PNG will be saved.
        """
        script_path = "/tmp/blender_scripts/planet_overview.py"
        return [
            self.blender_path,
            "--background",
            "--python", script_path,
        ]

    def get_all_preview_scripts(
        self,
        asset_paths: list[str],
        heightmap_path: str,
        biome_map_path: str,
        output_dir: str,
    ) -> dict[str, str]:
        """Return a dict mapping output filename to Blender script content.

        Includes one thumbnail script per asset plus the planet overview
        script.

        Parameters
        ----------
        asset_paths:
            Paths to the 3D asset files.
        heightmap_path:
            Path to the heightmap PNG.
        biome_map_path:
            Path to the biome map PNG.
        output_dir:
            Directory where all preview images will be written.
        """
        scripts: dict[str, str] = {}

        # Thumbnail scripts
        for asset_path in asset_paths:
            stem = Path(asset_path).stem
            output_name = f"{stem}_thumb.png"
            output_path = str(Path(output_dir) / output_name)
            scripts[output_name] = build_asset_thumbnail_script(
                asset_path, output_path,
            )

        # Overview script
        overview_output = str(Path(output_dir) / "planet_overview.png")
        scripts["planet_overview.png"] = build_planet_overview_script(
            heightmap_path, biome_map_path, overview_output,
        )

        return scripts
