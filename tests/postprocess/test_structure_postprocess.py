import pytest
from planetgen.postprocess.structure_postprocess import (
    snap_to_grid,
    build_grid_snap_script,
    StructurePostProcessor,
)
from planetgen.postprocess.flora_postprocess import (
    PostProcessPipeline,
    PostProcessStep,
)


def test_snap_to_grid_rounds_up():
    assert snap_to_grid(3.5, 2.0) == 4.0


def test_snap_to_grid_exact():
    assert snap_to_grid(4.0, 2.0) == 4.0


def test_snap_to_grid_small():
    assert snap_to_grid(0.5, 2.0) == 2.0


def test_snap_to_grid_custom_size():
    assert snap_to_grid(5.0, 3.0) == 6.0


def test_grid_snap_script_contains_operations():
    script = build_grid_snap_script(
        input_path="/tmp/structure.glb",
        output_path="/tmp/structure_snapped.glb",
        grid_size=2.0,
    )
    assert "import bpy" in script
    assert "math.ceil" in script
    assert "grid_size" in script
    assert "export" in script.lower()


def test_structure_pipeline_step_count():
    pp = StructurePostProcessor(target_lod0=15000, target_lod1=7500, grid_size=2.0)
    pipeline = pp.build_pipeline(
        input_path="/tmp/structure.glb",
        output_dir="/tmp/output/",
        asset_name="SM_Structure_House_A",
    )
    assert len(pipeline.steps) == 5


def test_structure_pipeline_step_names():
    pp = StructurePostProcessor(target_lod0=15000, target_lod1=7500, grid_size=2.0)
    pipeline = pp.build_pipeline(
        input_path="/tmp/structure.glb",
        output_dir="/tmp/output/",
        asset_name="SM_Structure_House_A",
    )
    expected_names = ["grid_snap", "decimate", "lod_chain", "collision", "export"]
    actual_names = [step.name for step in pipeline.steps]
    assert actual_names == expected_names


def test_structure_pipeline_lod_targets():
    pp = StructurePostProcessor(target_lod0=15000, target_lod1=7500, grid_size=2.0)
    pipeline = pp.build_pipeline(
        input_path="/tmp/structure.glb",
        output_dir="/tmp/output/",
        asset_name="SM_Structure_House_A",
    )
    decimate_step = pipeline.steps[1]
    assert decimate_step.name == "decimate"
    assert "15000" in decimate_step.script_content
