"""
World state models for the deterministic rules engine.

Defines the core data structures that represent the game world at any point
in time. All state is serializable to JSON for persistence and debugging.
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class Stat(str, Enum):
    """Player statistics that affect action outcomes."""

    TECH = "TECH"
    OBSERVE = "OBSERVE"
    CHARM = "CHARM"


@dataclass
class PacingState:
    """
    Tracks narrative pacing to control clue revelation timing.
    
    Tension accumulates through gameplay and determines which tier
    of clues can be discovered.
    """

    tension: int = 0
    tier: int = 1

    def __post_init__(self) -> None:
        self._update_tier()

    def _update_tier(self) -> None:
        """Derive tier from current tension level."""
        if self.tension >= 67:
            self.tier = 3
        elif self.tension >= 34:
            self.tier = 2
        else:
            self.tier = 1

    def add_tension(self, amount: int) -> int:
        """
        Add tension and update tier accordingly.
        
        Args:
            amount: Tension points to add (can be negative).
            
        Returns:
            The new tension value after clamping to [0, 100].
        """
        self.tension = max(0, min(100, self.tension + amount))
        self._update_tier()
        return self.tension

    def to_dict(self) -> dict[str, int]:
        """Serialize to dictionary."""
        return {"tension": self.tension, "tier": self.tier}

    @classmethod
    def from_dict(cls, data: dict[str, int]) -> "PacingState":
        """Deserialize from dictionary."""
        state = cls(tension=data.get("tension", 0))
        return state


@dataclass
class NPCState:
    """
    Tracks an NPC's relationship and status.
    
    Trust level affects dialogue options and information sharing.
    Flags track NPC-specific story progress.
    """

    npc_id: str
    trust: int = 0
    location_id: str | None = None
    flags: dict[str, bool] = field(default_factory=dict)
    met: bool = False

    def modify_trust(self, delta: int) -> int:
        """
        Modify trust level within bounds.
        
        Args:
            delta: Amount to change trust by.
            
        Returns:
            New trust value clamped to [-100, 100].
        """
        self.trust = max(-100, min(100, self.trust + delta))
        return self.trust

    def set_flag(self, flag: str, value: bool = True) -> None:
        """Set an NPC-specific flag."""
        self.flags[flag] = value

    def has_flag(self, flag: str) -> bool:
        """Check if a flag is set and true."""
        return self.flags.get(flag, False)

    def to_dict(self) -> dict[str, Any]:
        """Serialize to dictionary."""
        return {
            "npc_id": self.npc_id,
            "trust": self.trust,
            "location_id": self.location_id,
            "flags": self.flags.copy(),
            "met": self.met,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "NPCState":
        """Deserialize from dictionary."""
        return cls(
            npc_id=data["npc_id"],
            trust=data.get("trust", 0),
            location_id=data.get("location_id"),
            flags=data.get("flags", {}).copy(),
            met=data.get("met", False),
        )


@dataclass
class WorldState:
    """
    Complete game state at a point in time.
    
    This is the single source of truth for the game. The rules engine
    reads and modifies this state; the LLM can only observe summaries
    and request changes through structured intents.
    """

    location_id: str
    inventory: list[str] = field(default_factory=list)
    npc_states: dict[str, NPCState] = field(default_factory=dict)
    flags: dict[str, bool] = field(default_factory=dict)
    stats: dict[str, int] = field(default_factory=dict)
    pacing: PacingState = field(default_factory=PacingState)
    discovered_clues: list[str] = field(default_factory=list)
    time_of_day: str = "morning"

    def __post_init__(self) -> None:
        if not self.stats:
            self.stats = {
                Stat.TECH.value: 2,
                Stat.OBSERVE.value: 2,
                Stat.CHARM.value: 2,
            }

    def has_item(self, item_id: str) -> bool:
        """Check if player has an item in inventory."""
        return item_id in self.inventory

    def add_item(self, item_id: str) -> bool:
        """
        Add item to inventory if not already present.
        
        Returns:
            True if item was added, False if already had it.
        """
        if item_id not in self.inventory:
            self.inventory.append(item_id)
            return True
        return False

    def remove_item(self, item_id: str) -> bool:
        """
        Remove item from inventory.
        
        Returns:
            True if item was removed, False if not in inventory.
        """
        if item_id in self.inventory:
            self.inventory.remove(item_id)
            return True
        return False

    def set_flag(self, flag: str, value: bool = True) -> None:
        """Set a global game flag."""
        self.flags[flag] = value

    def has_flag(self, flag: str) -> bool:
        """Check if a flag is set and true."""
        return self.flags.get(flag, False)

    def get_stat(self, stat: str | Stat) -> int:
        """Get a stat value."""
        key = stat.value if isinstance(stat, Stat) else stat
        return self.stats.get(key, 0)

    def get_npc(self, npc_id: str) -> NPCState | None:
        """Get NPC state by ID."""
        return self.npc_states.get(npc_id)

    def discover_clue(self, clue_id: str) -> bool:
        """
        Mark a clue as discovered.
        
        Returns:
            True if clue was newly discovered, False if already known.
        """
        if clue_id not in self.discovered_clues:
            self.discovered_clues.append(clue_id)
            return True
        return False

    def has_discovered_clue(self, clue_id: str) -> bool:
        """Check if a clue has been discovered."""
        return clue_id in self.discovered_clues

    def to_dict(self) -> dict[str, Any]:
        """Serialize complete state to dictionary."""
        return {
            "location_id": self.location_id,
            "inventory": self.inventory.copy(),
            "npc_states": {
                npc_id: npc.to_dict() for npc_id, npc in self.npc_states.items()
            },
            "flags": self.flags.copy(),
            "stats": self.stats.copy(),
            "pacing": self.pacing.to_dict(),
            "discovered_clues": self.discovered_clues.copy(),
            "time_of_day": self.time_of_day,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "WorldState":
        """Deserialize from dictionary."""
        npc_states = {
            npc_id: NPCState.from_dict(npc_data)
            for npc_id, npc_data in data.get("npc_states", {}).items()
        }
        
        pacing_data = data.get("pacing", {})
        pacing = PacingState.from_dict(pacing_data) if pacing_data else PacingState()

        return cls(
            location_id=data["location_id"],
            inventory=data.get("inventory", []).copy(),
            npc_states=npc_states,
            flags=data.get("flags", {}).copy(),
            stats=data.get("stats", {}).copy(),
            pacing=pacing,
            discovered_clues=data.get("discovered_clues", []).copy(),
            time_of_day=data.get("time_of_day", "morning"),
        )

    def get_summary(self) -> dict[str, Any]:
        """
        Generate a condensed summary for LLM context.
        
        This provides enough information for the planner without
        exposing raw implementation details.
        """
        npc_summaries = []
        for npc_id, npc in self.npc_states.items():
            if npc.location_id == self.location_id:
                npc_summaries.append({
                    "id": npc_id,
                    "trust_level": "hostile" if npc.trust < -30 else
                                   "wary" if npc.trust < 0 else
                                   "neutral" if npc.trust < 30 else
                                   "friendly" if npc.trust < 70 else
                                   "trusted",
                    "met": npc.met,
                })

        return {
            "location": self.location_id,
            "inventory": self.inventory,
            "npcs_present": npc_summaries,
            "clues_found": len(self.discovered_clues),
            "tension_tier": self.pacing.tier,
            "time_of_day": self.time_of_day,
        }
