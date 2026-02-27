"""Bond mechanics for Delta Green — relationships that keep agents human."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Bond:
    name: str
    score: int
    is_dg: bool = False

    @property
    def is_broken(self) -> bool:
        return self.score <= 0

    def degrade(self, amount: int = 1) -> int:
        """Reduce bond score. Returns actual amount lost."""
        actual = min(amount, self.score)
        self.score = max(0, self.score - amount)
        return actual

    def to_dict(self) -> dict:
        return {"name": self.name, "score": self.score, "is_dg": self.is_dg}


def project_trauma(character, bond: Bond, san_loss: int) -> tuple[int, int]:
    """Project trauma onto a bond to reduce SAN loss.

    Reduces SAN loss by up to 4 points, costing bond score and 1d4 WP.
    Returns (reduced_san_loss, bond_damage).
    """
    from .dice import roll_d4

    if bond.is_broken:
        return san_loss, 0

    # Can reduce up to 4 SAN loss
    reduction = min(san_loss, 4, bond.score)
    bond_damage = reduction
    bond.degrade(bond_damage)

    wp_cost = roll_d4()
    character.willpower = max(0, character.willpower - wp_cost)

    return san_loss - reduction, bond_damage
