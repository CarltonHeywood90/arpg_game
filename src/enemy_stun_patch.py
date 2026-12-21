"""Add this default stun() hook to the base Enemy class in src/enemy.py."""


class EnemyStunMixin:
    """Copy the stun() method below directly onto class Enemy in src/enemy.py."""

    attack_cooldown_timer: float
    is_moving: bool

    def stun(self, duration: float = 0.0) -> None:
        """Default hook for enemies staggered by an Aegis Buckler parry."""
        self.attack_cooldown_timer = max(self.attack_cooldown_timer, duration)
        self.is_moving = False
