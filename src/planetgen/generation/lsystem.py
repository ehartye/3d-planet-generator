from __future__ import annotations

import math
import random
from dataclasses import dataclass, field


@dataclass
class LSystemGrammar:
    """Stochastic L-system grammar with weighted production rules."""
    axiom: str
    rules: dict[str, list[str]]
    angle: float = 25.7
    iterations: int = 3

    def generate(self, seed: int = 0) -> str:
        """Apply production rules iteratively to produce L-string."""
        rng = random.Random(seed)
        current = self.axiom

        for _ in range(self.iterations):
            next_str = []
            for char in current:
                if char in self.rules:
                    alternatives = self.rules[char]
                    next_str.append(rng.choice(alternatives))
                else:
                    next_str.append(char)
            current = "".join(next_str)

        return current


@dataclass
class TurtleState:
    """Turtle graphics state for 3D interpretation."""
    x: float = 0.0
    y: float = 0.0
    z: float = 0.0
    # Direction vector (heading)
    hx: float = 0.0
    hy: float = 1.0  # Default: pointing up
    hz: float = 0.0
    # Segment properties for current depth
    length: float = 1.0
    radius: float = 0.1
    depth: int = 0

    def copy(self) -> TurtleState:
        return TurtleState(
            self.x, self.y, self.z,
            self.hx, self.hy, self.hz,
            self.length, self.radius, self.depth,
        )


class LSystemInterpreter:
    """Interprets an L-string into 3D vertex/edge data using turtle graphics."""

    def __init__(
        self,
        segment_length: float = 1.0,
        segment_radius: float = 0.1,
        angle: float = 25.7,
        length_decay: float = 0.7,
        radius_decay: float = 0.7,
    ):
        self.segment_length = segment_length
        self.segment_radius = segment_radius
        self.angle = angle
        self.length_decay = length_decay
        self.radius_decay = radius_decay

    def _rotate_y(self, hx: float, hy: float, hz: float, angle_deg: float):
        """Rotate heading around Y axis (turn left/right)."""
        rad = math.radians(angle_deg)
        cos_a = math.cos(rad)
        sin_a = math.sin(rad)
        return (
            hx * cos_a + hz * sin_a,
            hy,
            -hx * sin_a + hz * cos_a,
        )

    def _rotate_x(self, hx: float, hy: float, hz: float, angle_deg: float):
        """Rotate heading around X axis (pitch up/down)."""
        rad = math.radians(angle_deg)
        cos_a = math.cos(rad)
        sin_a = math.sin(rad)
        return (
            hx,
            hy * cos_a - hz * sin_a,
            hy * sin_a + hz * cos_a,
        )

    def interpret(self, lstring: str) -> tuple[list[tuple[float, float, float]], list[tuple[int, int]]]:
        """Convert an L-string into vertices and edges.

        Returns:
            vertices: List of (x, y, z) positions.
            edges: List of (start_idx, end_idx) pairs.
        """
        state = TurtleState(
            length=self.segment_length,
            radius=self.segment_radius,
        )
        stack: list[TurtleState] = []

        vertices: list[tuple[float, float, float]] = [(state.x, state.y, state.z)]
        edges: list[tuple[int, int]] = []
        current_idx = 0

        for char in lstring:
            if char == "F":
                # Move forward, creating a segment
                new_x = state.x + state.hx * state.length
                new_y = state.y + state.hy * state.length
                new_z = state.z + state.hz * state.length

                new_idx = len(vertices)
                vertices.append((new_x, new_y, new_z))
                edges.append((current_idx, new_idx))

                state.x, state.y, state.z = new_x, new_y, new_z
                current_idx = new_idx

            elif char == "+":
                state.hx, state.hy, state.hz = self._rotate_y(
                    state.hx, state.hy, state.hz, self.angle
                )

            elif char == "-":
                state.hx, state.hy, state.hz = self._rotate_y(
                    state.hx, state.hy, state.hz, -self.angle
                )

            elif char == "&":
                state.hx, state.hy, state.hz = self._rotate_x(
                    state.hx, state.hy, state.hz, self.angle
                )

            elif char == "^":
                state.hx, state.hy, state.hz = self._rotate_x(
                    state.hx, state.hy, state.hz, -self.angle
                )

            elif char == "[":
                stack.append(state.copy())
                state.depth += 1
                state.length *= self.length_decay
                state.radius *= self.radius_decay

            elif char == "]":
                if stack:
                    parent = stack.pop()
                    state = parent
                    # Find the vertex closest to the restored position
                    for i, v in enumerate(vertices):
                        if (abs(v[0] - state.x) < 1e-6 and
                            abs(v[1] - state.y) < 1e-6 and
                            abs(v[2] - state.z) < 1e-6):
                            current_idx = i
                            break

        return vertices, edges


# Preset grammars for common flora types
PRESET_GRAMMARS: dict[str, LSystemGrammar] = {
    "simple_tree": LSystemGrammar(
        axiom="F",
        rules={"F": ["F[+F]F[-F]F", "F[+F][-F]", "FF[+F][-F]F"]},
        angle=25.7,
        iterations=4,
    ),
    "bush": LSystemGrammar(
        axiom="F",
        rules={"F": ["FF+[+F-F-F]-[-F+F+F]"]},
        angle=22.5,
        iterations=3,
    ),
    "grass": LSystemGrammar(
        axiom="F",
        rules={"F": ["F[+F]", "F[-F]", "FF"]},
        angle=15,
        iterations=3,
    ),
    "alien_tree": LSystemGrammar(
        axiom="F",
        rules={"F": ["F[+F][&F][-F][^F]", "FF[+F][-F]"]},
        angle=30,
        iterations=3,
    ),
    "coral": LSystemGrammar(
        axiom="F",
        rules={"F": ["F[+F]F[-F]+F", "FF[+F][-F]"]},
        angle=20,
        iterations=4,
    ),
    "mushroom": LSystemGrammar(
        axiom="FFF",
        rules={"F": ["F", "FF"]},
        angle=10,
        iterations=2,
    ),
}


def generate_flora_mesh(
    preset: str = "simple_tree",
    seed: int = 0,
    scale: float = 1.0,
    custom_grammar: LSystemGrammar | None = None,
) -> dict:
    """Generate flora mesh data from an L-system grammar.

    Args:
        preset: Name of preset grammar to use.
        seed: Random seed for stochastic rules.
        scale: Scale multiplier for the output.
        custom_grammar: Override preset with a custom grammar.

    Returns:
        Dict with 'vertices' and 'edges' keys.
    """
    grammar = custom_grammar or PRESET_GRAMMARS.get(preset)
    if grammar is None:
        raise ValueError(f"Unknown preset: {preset}")

    lstring = grammar.generate(seed=seed)

    interpreter = LSystemInterpreter(
        segment_length=scale,
        segment_radius=0.05 * scale,
        angle=grammar.angle,
    )

    vertices, edges = interpreter.interpret(lstring)
    return {"vertices": vertices, "edges": edges}
