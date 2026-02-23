import pytest
from planetgen.postprocess.flora_postprocess import (
    PostProcessStep,
    FloraPostProcessor,
    PostProcessPipeline,
    build_decimate_script,
    build_lod_script,
    build_collision_script,
    build_export_script,
)


def test_post_process_step_creation():
    step = PostProcessStep(
        name="decimate",
        description="Reduce poly count to target",
        script_content="import bpy\nbpy.ops.object.modifier_add(type='DECIMATE')",
        blender_args=["--background", "--python"],
    )
    assert step.name == "decimate"


def test_build_decimate_script():
    script = build_decimate_script(
        input_path="/tmp/flora.glb",
        output_path="/tmp/flora_retopo.glb",
        target_faces=2000,
    )
    assert "DECIMATE" in script or "decimate" in script.lower()
    assert "2000" in script
    assert "/tmp/flora.glb" in script


def test_build_lod_script():
    script = build_lod_script(
        input_path="/tmp/flora.glb",
        output_dir="/tmp/lods/",
        lod_ratios=[1.0, 0.5, 0.25],
    )
    assert "0.5" in script
    assert "0.25" in script


def test_build_collision_script():
    script = build_collision_script(
        input_path="/tmp/flora.glb",
        output_path="/tmp/flora_collision.glb",
        method="convex_hull",
    )
    assert "convex" in script.lower() or "hull" in script.lower()


def test_build_export_script():
    script = build_export_script(
        input_path="/tmp/flora.glb",
        output_path="/tmp/flora_final.fbx",
        apply_transforms=True,
        center_pivot=True,
    )
    assert ".fbx" in script.lower() or "export" in script.lower()


def test_flora_postprocessor_pipeline():
    pp = FloraPostProcessor(
        asset_class="flora_complex",
        target_lod0=8000,
        target_lod1=4000,
    )
    pipeline = pp.build_pipeline(
        input_path="/tmp/flora.glb",
        output_dir="/tmp/output/",
        asset_name="SM_LushJungle_Flora_CanopyTree_A",
    )
    assert isinstance(pipeline, PostProcessPipeline)
    assert len(pipeline.steps) >= 3  # decimate, LOD, collision, export
    assert all(isinstance(s, PostProcessStep) for s in pipeline.steps)


def test_flora_postprocessor_blender_commands():
    pp = FloraPostProcessor(
        asset_class="flora_simple",
        target_lod0=2000,
        target_lod1=1000,
    )
    pipeline = pp.build_pipeline(
        input_path="/tmp/grass.glb",
        output_dir="/tmp/output/",
        asset_name="SM_Desert_Flora_SpineCactus_A",
    )
    commands = pipeline.get_blender_commands(blender_path="blender")
    assert len(commands) > 0
    assert all("blender" in cmd[0] for cmd in commands)
