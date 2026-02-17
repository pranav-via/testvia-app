"""Random number generation with seeding for determinism."""

import random
from typing import Any


class RandomGenerator:
    """Seedable random number generator for deterministic tests."""

    def __init__(self, seed: int | None = None) -> None:
        """Initialize RNG optionally with a seed."""
        self.seed = seed
        if seed is not None:
            self._rng = random.Random(seed)
        else:
            self._rng = random.Random()

    def roll_dice(self) -> tuple[int, int]:
        """Roll two dice (1-6 each)."""
        return (self._rng.randint(1, 6), self._rng.randint(1, 6))

    def roll_two_dice(self) -> int:
        """Roll two dice and return sum (2-12)."""
        return sum(self.roll_dice())

    def shuffle(self, sequence: list[Any]) -> None:
        """Shuffle a list in place."""
        self._rng.shuffle(sequence)

    def choice(self, sequence: list[Any]) -> Any:
        """Return random element from sequence."""
        return self._rng.choice(sequence)

    def randint(self, a: int, b: int) -> int:
        """Return random integer in range [a, b]."""
        return self._rng.randint(a, b)

    def get_seed(self) -> int | None:
        """Return the seed."""
        return self.seed