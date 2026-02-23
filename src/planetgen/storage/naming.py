from __future__ import annotations

import re


def _pascal_case(s: str) -> str:
    """Convert snake_case or space-separated to PascalCase."""
    return "".join(word.capitalize() for word in re.split(r"[_\s]+", s))


def asset_name(biome: str, category: str, name: str, variant: str = "A") -> str:
    """Generate Unreal-style asset name: SM_[Biome]_[Category]_[Name]_[Variant]."""
    return f"SM_{_pascal_case(biome)}_{_pascal_case(category)}_{_pascal_case(name)}_{variant}"


def texture_name(base_name: str, map_type: str, resolution: int) -> str:
    """Generate texture name: T_[BaseName]_[MapType]_[Res]."""
    res_label = f"{resolution // 1024}K" if resolution >= 1024 else str(resolution)
    return f"T_{base_name}_{map_type}_{res_label}"


_VALID_PATTERN = re.compile(r"^SM_[A-Z][A-Za-z0-9]+(_[A-Z][A-Za-z0-9]*){2,}$")


def validate_name(name: str) -> bool:
    """Check if asset name matches convention."""
    return bool(_VALID_PATTERN.match(name))
