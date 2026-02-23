from planetgen.export.preview import (
    CameraPreset,
    CAMERA_PRESETS,
    build_camera_setup_script,
    build_asset_thumbnail_script,
    build_planet_overview_script,
    PreviewGenerator,
)


# ---------- CameraPreset tests ----------


def test_camera_preset_isometric():
    preset = CAMERA_PRESETS["isometric"]
    assert preset.name == "isometric"
    assert preset.location == (10, -10, 10)
    assert preset.rotation == (0.9553, 0.0, 0.7854)
    assert preset.ortho_scale == 10.0


def test_camera_presets_all_exist():
    assert "isometric" in CAMERA_PRESETS
    assert "top_down" in CAMERA_PRESETS
    assert "thumbnail" in CAMERA_PRESETS
    assert len(CAMERA_PRESETS) == 3
    assert all(isinstance(v, CameraPreset) for v in CAMERA_PRESETS.values())


# ---------- build_camera_setup_script tests ----------


def test_build_camera_setup_script():
    preset = CAMERA_PRESETS["isometric"]
    script = build_camera_setup_script(preset)
    assert "import bpy" in script
    assert "10" in script  # location x component
    assert "-10" in script  # location y component
    assert "ORTHO" in script or "ortho_scale" in script
    assert "10.0" in script  # ortho_scale


# ---------- build_asset_thumbnail_script tests ----------


def test_build_asset_thumbnail_script():
    script = build_asset_thumbnail_script(
        input_path="/tmp/asset.glb",
        output_path="/tmp/thumbnail.png",
    )
    assert "import bpy" in script
    assert "/tmp/asset.glb" in script
    assert "/tmp/thumbnail.png" in script
    # Should contain camera setup
    assert "camera" in script.lower() or "Camera" in script
    # Should contain render call
    assert "render" in script.lower()


def test_build_asset_thumbnail_resolution():
    script = build_asset_thumbnail_script(
        input_path="/tmp/asset.glb",
        output_path="/tmp/thumbnail.png",
        resolution=256,
    )
    assert "256" in script


def test_thumbnail_script_transparent_bg():
    script = build_asset_thumbnail_script(
        input_path="/tmp/asset.glb",
        output_path="/tmp/thumbnail.png",
    )
    # Should set transparent background (film_transparent or RGBA)
    assert "film_transparent" in script or "RGBA" in script


# ---------- build_planet_overview_script tests ----------


def test_build_planet_overview_script():
    script = build_planet_overview_script(
        heightmap_path="/tmp/heightmap.png",
        biome_map_path="/tmp/biome_map.png",
        output_path="/tmp/overview.png",
    )
    assert "import bpy" in script
    assert "/tmp/heightmap.png" in script
    assert "/tmp/biome_map.png" in script
    assert "/tmp/overview.png" in script
    assert "render" in script.lower()


# ---------- PreviewGenerator tests ----------


def test_preview_generator_thumbnail_commands():
    gen = PreviewGenerator(blender_path="blender")
    assets = ["/tmp/a.glb", "/tmp/b.glb", "/tmp/c.glb"]
    commands = gen.get_thumbnail_commands(assets, "/tmp/output/")
    assert len(commands) == 3
    for cmd in commands:
        assert cmd[0] == "blender"
        assert "--background" in cmd
        assert "--python" in cmd


def test_preview_generator_overview_command():
    gen = PreviewGenerator(blender_path="/usr/bin/blender")
    cmd = gen.get_overview_command(
        heightmap_path="/tmp/heightmap.png",
        biome_map_path="/tmp/biome_map.png",
        output_path="/tmp/overview.png",
    )
    assert isinstance(cmd, list)
    assert cmd[0] == "/usr/bin/blender"
    assert "--background" in cmd
    assert "--python" in cmd


def test_preview_generator_all_scripts():
    gen = PreviewGenerator()
    assets = ["/tmp/tree.glb", "/tmp/rock.glb"]
    scripts = gen.get_all_preview_scripts(
        asset_paths=assets,
        heightmap_path="/tmp/heightmap.png",
        biome_map_path="/tmp/biome_map.png",
        output_dir="/tmp/previews/",
    )
    assert isinstance(scripts, dict)
    # Should have one entry per asset thumbnail + one overview
    assert len(scripts) == 3
    # All values should be script strings
    for filename, script_content in scripts.items():
        assert isinstance(filename, str)
        assert isinstance(script_content, str)
        assert "import bpy" in script_content
