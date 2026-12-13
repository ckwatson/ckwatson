"""Run every shipped puzzle through the real simulation and plotting path.

The unit tests use tiny hand-made mechanisms, so they can pass while the real
puzzles fail (for example after a NumPy or Matplotlib upgrade). These tests
feed each puzzle its own answer and a partial answer, and check the score.
"""

import json
from pathlib import Path

import pytest

from web.run_simulation import simulate_experiments_and_plot

PUZZLES_DIR = Path(__file__).resolve().parent.parent / "puzzles"
PUZZLE_NAMES = sorted(p.stem for p in PUZZLES_DIR.glob("*.json") if p.stem != "schema")


def load_puzzle(name: str) -> dict:
    return json.loads((PUZZLES_DIR / f"{name}.json").read_text())


def reactions_from_coefficients(puzzle: dict) -> list[list[str]]:
    """Turn the puzzle's coefficient array back into [R1, R2, P1, P2] slots,
    the shape the play page sends."""
    species = sorted(puzzle["coefficient_dict"], key=puzzle["coefficient_dict"].get)
    reactions = []
    for row in puzzle["coefficient_array"]:
        reactants, products = [], []
        for name, coefficient in zip(species, row):
            if coefficient < 0:
                reactants += [name] * int(-coefficient)
            elif coefficient > 0:
                products += [name] * int(coefficient)
        reactions.append((reactants + ["", ""])[:2] + (products + ["", ""])[:2])
    return reactions


def run(puzzle_name: str, reactions: list[list[str]]):
    puzzle = load_puzzle(puzzle_name)
    temperature = 298.15
    data = {
        "jobID": f"test-{puzzle_name}",
        "puzzle": puzzle_name,
        "reactions": reactions,
        "temperature": temperature,
        "conditions": [
            {"name": reagent, "amount": 1.0, "temperature": 298.15}
            for reagent in puzzle["reagentPERs"]
        ],
    }
    return simulate_experiments_and_plot(data, puzzle, temperature)


def test_puzzles_are_found():
    assert len(PUZZLE_NAMES) >= 5


@pytest.mark.parametrize("puzzle_name", PUZZLE_NAMES)
def test_exact_answer_scores_near_100(puzzle_name):
    reactions = reactions_from_coefficients(load_puzzle(puzzle_name))
    plot_combined, plot_individual, score = run(puzzle_name, reactions)
    assert score > 99.0
    for svg in (plot_combined, plot_individual):
        assert svg.startswith("<svg")
        assert svg.rstrip().endswith("</svg>")


@pytest.mark.parametrize("puzzle_name", PUZZLE_NAMES)
def test_partial_answer_scores_lower(puzzle_name):
    reactions = reactions_from_coefficients(load_puzzle(puzzle_name))
    _, _, score = run(puzzle_name, reactions[:1])
    assert 0.0 <= score < 90.0
