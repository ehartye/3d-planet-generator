import pytest
from planetgen.postprocess.fauna_postprocess import (
    build_capsule_collision_script,
    FaunaPostProcessor,
)
from planetgen.postprocess.flora_postprocess import (
    PostProcessPipeline,
    PostProcessStep,
)


def test_capsule_collision_script_content():
    script = build_capsule_collision_script(
        input_path="/tmp/fauna.glb",
        output_path="/tmp/fauna_capsule.glb",
    )
    assert "import bpy" in script
    assert "primitive_cylinder_add" in script
    assert "UCX_capsule_collision" in script
    assert "export" in script.lower()


def test_fauna_pipeline_step_count():
    pp = FaunaPostProcessor()
    pipeline = pp.build_pipeline(
        input_path="/tmp/fauna.glb",
        output_dir="/tmp/output/",
        asset_name="SM_Fauna_Wolf_A",
    )
    assert len(pipeline.steps) == 4


def test_fauna_pipeline_step_names():
    pp = FaunaPostProcessor()
    pipeline = pp.build_pipeline(
        input_path="/tmp/fauna.glb",
        output_dir="/tmp/output/",
        asset_name="SM_Fauna_Wolf_A",
    )
    expected_names = ["decimate", "lod_chain", "capsule_collision", "export"]
    actual_names = [step.name for step in pipeline.steps]
    assert actual_names == expected_names


def test_fauna_pipeline_three_lod_levels():
    pp = FaunaPostProcessor(target_lod0=20000, target_lod1=10000, target_lod2=5000)
    pipeline = pp.build_pipeline(
        input_path="/tmp/fauna.glb",
        output_dir="/tmp/output/",
        asset_name="SM_Fauna_Wolf_A",
    )
    lod_step = pipeline.steps[1]
    assert lod_step.name == "lod_chain"
    # Check that 3 LOD ratios are present: 1.0, 0.5, 0.25
    assert "1.0" in lod_step.script_content
    assert "0.5" in lod_step.script_content
    assert "0.25" in lod_step.script_content


def test_fauna_pipeline_default_targets():
    pp = FaunaPostProcessor()
    assert pp.target_lod0 == 20000
    assert pp.target_lod1 == 10000
    assert pp.target_lod2 == 5000


def test_fauna_pipeline_custom_targets():
    pp = FaunaPostProcessor(target_lod0=15000, target_lod1=7500, target_lod2=3000)
    assert pp.target_lod0 == 15000
    assert pp.target_lod1 == 7500
    assert pp.target_lod2 == 3000
    pipeline = pp.build_pipeline(
        input_path="/tmp/fauna.glb",
        output_dir="/tmp/output/",
        asset_name="SM_Fauna_Deer_A",
    )
    # Verify decimate step uses the custom LOD0 target
    decimate_step = pipeline.steps[0]
    assert "15000" in decimate_step.script_content
    # Verify LOD ratios reflect custom targets: 1.0, 7500/15000=0.5, 3000/15000=0.2
    lod_step = pipeline.steps[1]
    assert "0.5" in lod_step.script_content
    assert "0.2" in lod_step.script_content


def test_fauna_pipeline_capsule_not_convex():
    pp = FaunaPostProcessor()
    pipeline = pp.build_pipeline(
        input_path="/tmp/fauna.glb",
        output_dir="/tmp/output/",
        asset_name="SM_Fauna_Wolf_A",
    )
    collision_step = pipeline.steps[2]
    # Step name must be capsule_collision, not collision
    assert collision_step.name == "capsule_collision"
    # Script must contain capsule-related content
    assert "capsule" in collision_step.script_content.lower()
    # Script must NOT use convex hull approach
    assert "convex_hull" not in collision_step.script_content


def test_fauna_pipeline_blender_commands():
    pp = FaunaPostProcessor()
    pipeline = pp.build_pipeline(
        input_path="/tmp/fauna.glb",
        output_dir="/tmp/output/",
        asset_name="SM_Fauna_Wolf_A",
    )
    commands = pipeline.get_blender_commands(blender_path="blender")
    assert len(commands) == 4
    assert all("blender" in cmd[0] for cmd in commands)
