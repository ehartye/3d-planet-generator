from __future__ import annotations

from dataclasses import dataclass

from planetgen.storage.naming import validate_name


@dataclass
class ValidationResult:
    check_name: str
    passed: bool
    message: str = ""


def check_poly_count(count: int, budget: int) -> ValidationResult:
    passed = count <= budget
    msg = "" if passed else f"Poly count {count} exceeds budget {budget}"
    return ValidationResult("poly_count", passed, msg)


def check_bounding_box(
    dimensions: tuple[float, float, float],
    max_bounds: tuple[float, float, float],
) -> ValidationResult:
    passed = all(d <= m for d, m in zip(dimensions, max_bounds))
    msg = ""
    if not passed:
        msg = f"Dimensions {dimensions} exceed max bounds {max_bounds}"
    return ValidationResult("bounding_box", passed, msg)


def check_naming_convention(name: str) -> ValidationResult:
    passed = validate_name(name)
    msg = "" if passed else f"Name '{name}' does not match SM_[Pascal]_[Pascal]_... convention"
    return ValidationResult("naming", passed, msg)


def check_textures_present(
    present: list[str],
    required: list[str],
) -> ValidationResult:
    missing = [r for r in required if r not in present]
    passed = len(missing) == 0
    msg = "" if passed else f"Missing texture maps: {', '.join(missing)}"
    return ValidationResult("textures", passed, msg)


def run_all_checks(
    poly_count: int,
    poly_budget: int,
    dimensions: tuple[float, float, float],
    max_bounds: tuple[float, float, float],
    asset_name: str,
    textures_present: list[str],
    textures_required: list[str],
) -> list[ValidationResult]:
    return [
        check_poly_count(poly_count, poly_budget),
        check_bounding_box(dimensions, max_bounds),
        check_naming_convention(asset_name),
        check_textures_present(textures_present, textures_required),
    ]
