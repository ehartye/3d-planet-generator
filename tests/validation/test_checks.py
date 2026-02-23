import pytest
from planetgen.validation.checks import (
    ValidationResult,
    check_poly_count,
    check_bounding_box,
    check_naming_convention,
    check_textures_present,
    run_all_checks,
)


def test_check_poly_count_pass():
    result = check_poly_count(1500, budget=2000)
    assert result.passed is True


def test_check_poly_count_fail():
    result = check_poly_count(3000, budget=2000)
    assert result.passed is False
    assert "poly" in result.message.lower()


def test_check_bounding_box_pass():
    result = check_bounding_box(
        dimensions=(1.5, 1.0, 2.0),
        max_bounds=(3.0, 3.0, 3.0),
    )
    assert result.passed is True


def test_check_bounding_box_fail():
    result = check_bounding_box(
        dimensions=(5.0, 1.0, 2.0),
        max_bounds=(3.0, 3.0, 3.0),
    )
    assert result.passed is False


def test_check_naming_convention():
    assert check_naming_convention("SM_VolcanicBadlands_Mineral_Obsidian_A").passed is True
    assert check_naming_convention("bad name").passed is False


def test_check_textures_present():
    result = check_textures_present(
        present=["albedo", "normal", "roughness"],
        required=["albedo", "normal", "roughness"],
    )
    assert result.passed is True


def test_check_textures_missing():
    result = check_textures_present(
        present=["albedo"],
        required=["albedo", "normal", "roughness"],
    )
    assert result.passed is False
    assert "normal" in result.message.lower() or "roughness" in result.message.lower()


def test_run_all_checks():
    results = run_all_checks(
        poly_count=1500,
        poly_budget=2000,
        dimensions=(1.0, 1.0, 1.5),
        max_bounds=(3.0, 3.0, 3.0),
        asset_name="SM_Test_Mineral_Rock_A",
        textures_present=["albedo", "normal", "roughness"],
        textures_required=["albedo", "normal", "roughness"],
    )
    assert all(r.passed for r in results)


def test_run_all_checks_with_failures():
    results = run_all_checks(
        poly_count=5000,
        poly_budget=2000,
        dimensions=(5.0, 5.0, 5.0),
        max_bounds=(3.0, 3.0, 3.0),
        asset_name="bad name",
        textures_present=["albedo"],
        textures_required=["albedo", "normal", "roughness"],
    )
    failures = [r for r in results if not r.passed]
    assert len(failures) >= 3
