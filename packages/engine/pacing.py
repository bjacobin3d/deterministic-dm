"""
Pacing controller for narrative tension management.

Controls the flow of revelations by gating clues based on accumulated
tension levels, preventing premature spoilers while building toward
dramatic reveals.
"""

from dataclasses import dataclass
from enum import Enum
from typing import Any

from .world_state import PacingState


class TensionEvent(str, Enum):
    """Events that modify tension levels."""

    CLUE_DISCOVERED = "CLUE_DISCOVERED"
    DANGER_ENCOUNTERED = "DANGER_ENCOUNTERED"
    CONFLICT_OCCURRED = "CONFLICT_OCCURRED"
    TIME_PASSED = "TIME_PASSED"
    NPC_TRUST_GAINED = "NPC_TRUST_GAINED"
    NPC_TRUST_LOST = "NPC_TRUST_LOST"
    MYSTERY_DEEPENED = "MYSTERY_DEEPENED"


@dataclass
class ClueDefinition:
    """Static definition of a clue and its unlock requirements."""

    id: str
    name: str
    description: str
    min_tier: int
    location_id: str | None = None
    required_item: str | None = None
    required_npc: str | None = None
    required_flags: list[str] | None = None
    tension_reward: int = 5
    triples: list[dict[str, Any]] | None = None


class PacingController:
    """
    Manages narrative pacing through tension accumulation.
    
    The controller tracks tension and determines which tier of clues
    are available for discovery. Higher tension unlocks more significant
    revelations.
    """

    TENSION_MODIFIERS: dict[TensionEvent, int] = {
        TensionEvent.CLUE_DISCOVERED: 8,
        TensionEvent.DANGER_ENCOUNTERED: 15,
        TensionEvent.CONFLICT_OCCURRED: 12,
        TensionEvent.TIME_PASSED: 3,
        TensionEvent.NPC_TRUST_GAINED: 2,
        TensionEvent.NPC_TRUST_LOST: 5,
        TensionEvent.MYSTERY_DEEPENED: 10,
    }

    def __init__(
        self,
        clue_definitions: dict[str, ClueDefinition],
        pacing_state: PacingState | None = None,
    ) -> None:
        """
        Initialize the pacing controller.
        
        Args:
            clue_definitions: Map of clue IDs to definitions.
            pacing_state: Optional existing pacing state.
        """
        self.clues = clue_definitions
        self.state = pacing_state or PacingState()

    def apply_event(
        self,
        event: TensionEvent,
        modifier: int | None = None,
    ) -> tuple[int, int]:
        """
        Apply a tension-modifying event.
        
        Args:
            event: The type of event that occurred.
            modifier: Optional override for the tension change.
            
        Returns:
            Tuple of (new_tension, tier_changed_to or 0 if unchanged).
        """
        old_tier = self.state.tier
        delta = modifier if modifier is not None else self.TENSION_MODIFIERS.get(event, 0)
        new_tension = self.state.add_tension(delta)
        
        tier_change = self.state.tier if self.state.tier != old_tier else 0
        return (new_tension, tier_change)

    def get_available_clues(
        self,
        location_id: str,
        discovered: list[str],
        inventory: list[str],
        flags: dict[str, bool],
        npc_present: list[str] | None = None,
    ) -> list[ClueDefinition]:
        """
        Get clues that can currently be discovered.
        
        Filters clues based on:
        - Current tier threshold
        - Location requirements
        - Item requirements
        - NPC requirements
        - Flag requirements
        - Not already discovered
        
        Args:
            location_id: Current location.
            discovered: List of already discovered clue IDs.
            inventory: Player's current inventory.
            flags: Current game flags.
            npc_present: NPCs at current location.
            
        Returns:
            List of discoverable clue definitions.
        """
        available = []
        
        for clue_id, clue in self.clues.items():
            if clue_id in discovered:
                continue
                
            if clue.min_tier > self.state.tier:
                continue
            
            if clue.location_id and clue.location_id != location_id:
                continue
            
            if clue.required_item and clue.required_item not in inventory:
                continue
            
            if clue.required_npc:
                if not npc_present or clue.required_npc not in npc_present:
                    continue
            
            if clue.required_flags:
                if not all(flags.get(f, False) for f in clue.required_flags):
                    continue
            
            available.append(clue)
        
        return available

    def get_clue_by_id(self, clue_id: str) -> ClueDefinition | None:
        """Get a clue definition by ID."""
        return self.clues.get(clue_id)

    def calculate_discovery_tension(self, clue: ClueDefinition) -> int:
        """
        Calculate tension reward for discovering a clue.
        
        Higher tier clues provide more tension increase.
        """
        base = clue.tension_reward
        tier_bonus = (clue.min_tier - 1) * 3
        return base + tier_bonus

    def get_tier_description(self) -> str:
        """Get a human-readable description of the current tier."""
        match self.state.tier:
            case 1:
                return "Early investigation - surface clues available"
            case 2:
                return "Building tension - contradictions and red herrings emerge"
            case 3:
                return "Approaching climax - key revelations can be unlocked"
            case _:
                return "Unknown tier"

    def get_state_summary(self) -> dict[str, Any]:
        """Get a summary of pacing state for the inspector."""
        return {
            "tension": self.state.tension,
            "tier": self.state.tier,
            "tier_description": self.get_tier_description(),
            "next_tier_at": 34 if self.state.tier == 1 else 67 if self.state.tier == 2 else None,
            "progress_to_next": self._calculate_tier_progress(),
        }

    def _calculate_tier_progress(self) -> float:
        """Calculate progress toward next tier as percentage."""
        if self.state.tier == 3:
            return 1.0
            
        if self.state.tier == 1:
            return self.state.tension / 33
        else:
            return (self.state.tension - 33) / 33
