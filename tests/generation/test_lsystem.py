import numpy as np
import pytest
from planetgen.generation.lsystem import (
    LSystemGrammar,
    LSystemInterpreter,
    generate_flora_mesh,
    PRESET_GRAMMARS,
)


def test_grammar_rewrite_simple():
    grammar = LSystemGrammar(
        axiom="F",
        rules={"F": ["F[+F]F[-F]F"]},
        angle=25.7,
        iterations=1,
    )
    result = grammar.generate(seed=42)
    assert "F" in result
    assert "[" in result
    assert "+" in result


def test_grammar_rewrite_deterministic():
    grammar = LSystemGrammar(
        axiom="F",
        rules={"F": ["F[+F][-F]"]},
        angle=30,
        iterations=2,
    )
    r1 = grammar.generate(seed=42)
    r2 = grammar.generate(seed=42)
    assert r1 == r2


def test_grammar_stochastic_variation():
    grammar = LSystemGrammar(
        axiom="F",
        rules={"F": ["F[+F][-F]", "F[+F]F", "FF[-F]"]},
        angle=25,
        iterations=2,
    )
    # Different seeds should sometimes produce different results
    results = {grammar.generate(seed=i) for i in range(20)}
    assert len(results) > 1


def test_interpreter_produces_vertices():
    grammar = LSystemGrammar(
        axiom="F",
        rules={"F": ["F[+F][-F]"]},
        angle=30,
        iterations=2,
    )
    lstring = grammar.generate(seed=42)

    interp = LSystemInterpreter(
        segment_length=1.0,
        segment_radius=0.1,
        angle=grammar.angle,
        length_decay=0.7,
        radius_decay=0.7,
    )
    vertices, edges = interp.interpret(lstring)

    assert len(vertices) > 0
    assert len(edges) > 0
    assert isinstance(vertices[0], tuple)
    assert len(vertices[0]) == 3  # x, y, z


def test_interpreter_branches_diverge():
    interp = LSystemInterpreter(
        segment_length=1.0,
        segment_radius=0.1,
        angle=45,
    )
    vertices, edges = interp.interpret("F[+F][-F]")

    # Should have at least 4 vertices (start, forward, left branch, right branch)
    assert len(vertices) >= 4


def test_preset_grammars_exist():
    assert "simple_tree" in PRESET_GRAMMARS
    assert "bush" in PRESET_GRAMMARS
    assert "grass" in PRESET_GRAMMARS


def test_generate_flora_mesh():
    result = generate_flora_mesh(
        preset="simple_tree",
        seed=42,
        scale=2.0,
    )
    assert "vertices" in result
    assert "edges" in result
    assert len(result["vertices"]) > 0
