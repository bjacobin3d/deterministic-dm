"""
Rules engine for action validation.

Defines the core game rules that determine whether actions are legal
and what outcomes they produce. All randomness uses seeded RNG for
reproducibility.
"""

import random
from dataclasses import dataclass
from enum import Enum
from typing import Any

from .world_state import WorldState, Stat


class ActionType(str, Enum):
    """Valid player actions."""

    MOVE = "MOVE"
    SEARCH = "SEARCH"
    TALK = "TALK"
    USE_ITEM = "USE_ITEM"
    EXAMINE = "EXAMINE"
    WAIT = "WAIT"


class ReasonCode(str, Enum):
    """Codes explaining why an action was accepted or rejected."""

    SUCCESS = "SUCCESS"
    FAILED_CHECK = "FAILED_CHECK"
    IMPOSSIBLE_ACTION = "IMPOSSIBLE_ACTION"
    INVALID_TARGET = "INVALID_TARGET"
    MISSING_ITEM = "MISSING_ITEM"
    LOCATION_LOCKED = "LOCATION_LOCKED"
    NPC_NOT_PRESENT = "NPC_NOT_PRESENT"
    NPC_HOSTILE = "NPC_HOSTILE"
    ALREADY_SEARCHED = "ALREADY_SEARCHED"
    ITEM_NOT_USABLE = "ITEM_NOT_USABLE"
    NO_EFFECT = "NO_EFFECT"


@dataclass
class ActionValidation:
    """Result of validating an action before execution."""

    valid: bool
    reason: ReasonCode
    message: str
    required_check: str | None = None
    difficulty: int = 0


@dataclass
class LocationData:
    """Static data about a location."""

    id: str
    name: str
    description: str
    adjacent: list[str]
    locked: bool = False
    required_item: str | None = None
    searchable_items: list[str] | None = None
    searchable_clues: list[str] | None = None


@dataclass
class NPCData:
    """Static data about an NPC."""

    id: str
    name: str
    description: str
    initial_location: str | None
    talk_requirements: dict[str, Any] | None = None


class RulesEngine:
    """
    Validates and resolves game actions according to defined rules.
    
    Uses campaign data to determine valid actions and their outcomes.
    All random elements use seeded RNG for deterministic replay.
    """

    def __init__(
        self,
        locations: dict[str, LocationData],
        npcs: dict[str, NPCData],
        seed: int,
        turn_number: int = 0,
    ) -> None:
        """
        Initialize the rules engine.
        
        Args:
            locations: Map of location IDs to location data.
            npcs: Map of NPC IDs to NPC data.
            seed: Base seed for RNG.
            turn_number: Current turn number for RNG seeding.
        """
        self.locations = locations
        self.npcs = npcs
        self.seed = seed
        self.turn_number = turn_number
        self._rng = random.Random(seed + turn_number)

    def set_turn(self, turn_number: int) -> None:
        """Update turn number and reseed RNG."""
        self.turn_number = turn_number
        self._rng = random.Random(self.seed + turn_number)

    def roll_check(self, stat: str, difficulty: int, state: WorldState) -> tuple[bool, int]:
        """
        Perform a skill check.
        
        Args:
            stat: The stat to check (TECH, OBSERVE, CHARM).
            difficulty: Target number to beat (1-10).
            state: Current world state for stat values.
            
        Returns:
            Tuple of (success, roll_value).
        """
        stat_value = state.get_stat(stat)
        roll = self._rng.randint(1, 6)
        total = roll + stat_value
        return (total >= difficulty, total)

    def validate_move(
        self,
        target: str,
        state: WorldState,
    ) -> ActionValidation:
        """Validate a MOVE action."""
        current = self.locations.get(state.location_id)
        if not current:
            return ActionValidation(
                valid=False,
                reason=ReasonCode.IMPOSSIBLE_ACTION,
                message="Current location not found in campaign data",
            )

        if target not in current.adjacent:
            return ActionValidation(
                valid=False,
                reason=ReasonCode.INVALID_TARGET,
                message=f"Cannot reach {target} from {state.location_id}",
            )

        target_location = self.locations.get(target)
        if not target_location:
            return ActionValidation(
                valid=False,
                reason=ReasonCode.INVALID_TARGET,
                message=f"Unknown location: {target}",
            )

        if target_location.locked:
            if target_location.required_item:
                if not state.has_item(target_location.required_item):
                    return ActionValidation(
                        valid=False,
                        reason=ReasonCode.LOCATION_LOCKED,
                        message=f"{target} is locked. Requires: {target_location.required_item}",
                    )
            else:
                return ActionValidation(
                    valid=False,
                    reason=ReasonCode.LOCATION_LOCKED,
                    message=f"{target} is locked",
                )

        return ActionValidation(
            valid=True,
            reason=ReasonCode.SUCCESS,
            message=f"Can move to {target}",
        )

    def validate_search(
        self,
        target: str | None,
        state: WorldState,
    ) -> ActionValidation:
        """Validate a SEARCH action."""
        search_key = f"searched_{state.location_id}"
        if target:
            search_key = f"searched_{state.location_id}_{target}"
            
        if state.has_flag(search_key):
            return ActionValidation(
                valid=False,
                reason=ReasonCode.ALREADY_SEARCHED,
                message="Already searched this area",
            )

        return ActionValidation(
            valid=True,
            reason=ReasonCode.SUCCESS,
            message="Can search",
            required_check=Stat.OBSERVE.value,
            difficulty=4,
        )

    def validate_talk(
        self,
        target: str,
        state: WorldState,
    ) -> ActionValidation:
        """Validate a TALK action."""
        npc_data = self.npcs.get(target)
        if not npc_data:
            return ActionValidation(
                valid=False,
                reason=ReasonCode.INVALID_TARGET,
                message=f"Unknown NPC: {target}",
            )

        npc_state = state.get_npc(target)
        if not npc_state:
            return ActionValidation(
                valid=False,
                reason=ReasonCode.NPC_NOT_PRESENT,
                message=f"{target} is not available",
            )

        if npc_state.location_id != state.location_id:
            return ActionValidation(
                valid=False,
                reason=ReasonCode.NPC_NOT_PRESENT,
                message=f"{target} is not at this location",
            )

        if npc_state.trust < -50:
            return ActionValidation(
                valid=False,
                reason=ReasonCode.NPC_HOSTILE,
                message=f"{target} refuses to speak with you",
            )

        return ActionValidation(
            valid=True,
            reason=ReasonCode.SUCCESS,
            message=f"Can talk to {target}",
            required_check=Stat.CHARM.value if npc_state.trust < 0 else None,
            difficulty=5 if npc_state.trust < 0 else 0,
        )

    def validate_use_item(
        self,
        item: str,
        target: str | None,
        state: WorldState,
    ) -> ActionValidation:
        """Validate a USE_ITEM action."""
        if not state.has_item(item):
            return ActionValidation(
                valid=False,
                reason=ReasonCode.MISSING_ITEM,
                message=f"You don't have {item}",
            )

        return ActionValidation(
            valid=True,
            reason=ReasonCode.SUCCESS,
            message=f"Can use {item}",
            required_check=Stat.TECH.value,
            difficulty=3,
        )

    def validate_examine(
        self,
        target: str,
        state: WorldState,
    ) -> ActionValidation:
        """Validate an EXAMINE action."""
        if target in state.inventory:
            return ActionValidation(
                valid=True,
                reason=ReasonCode.SUCCESS,
                message=f"Can examine {target} from inventory",
            )

        location = self.locations.get(state.location_id)
        if location and location.searchable_items:
            if target in location.searchable_items:
                return ActionValidation(
                    valid=True,
                    reason=ReasonCode.SUCCESS,
                    message=f"Can examine {target} at location",
                    required_check=Stat.OBSERVE.value,
                    difficulty=3,
                )

        return ActionValidation(
            valid=True,
            reason=ReasonCode.SUCCESS,
            message=f"Can attempt to examine {target}",
            required_check=Stat.OBSERVE.value,
            difficulty=4,
        )

    def validate_wait(
        self,
        state: WorldState,
    ) -> ActionValidation:
        """Validate a WAIT action. Always valid."""
        return ActionValidation(
            valid=True,
            reason=ReasonCode.SUCCESS,
            message="Waiting...",
        )

    def validate_action(
        self,
        action_type: ActionType,
        target: str | None,
        state: WorldState,
        item: str | None = None,
    ) -> ActionValidation:
        """
        Validate any action type.
        
        Args:
            action_type: The type of action to validate.
            target: Target of the action (location, NPC, object).
            state: Current world state.
            item: Item to use (for USE_ITEM actions).
            
        Returns:
            ActionValidation result.
        """
        match action_type:
            case ActionType.MOVE:
                if not target:
                    return ActionValidation(
                        valid=False,
                        reason=ReasonCode.INVALID_TARGET,
                        message="MOVE requires a target location",
                    )
                return self.validate_move(target, state)
            
            case ActionType.SEARCH:
                return self.validate_search(target, state)
            
            case ActionType.TALK:
                if not target:
                    return ActionValidation(
                        valid=False,
                        reason=ReasonCode.INVALID_TARGET,
                        message="TALK requires a target NPC",
                    )
                return self.validate_talk(target, state)
            
            case ActionType.USE_ITEM:
                if not item:
                    return ActionValidation(
                        valid=False,
                        reason=ReasonCode.MISSING_ITEM,
                        message="USE_ITEM requires an item",
                    )
                return self.validate_use_item(item, target, state)
            
            case ActionType.EXAMINE:
                if not target:
                    return ActionValidation(
                        valid=False,
                        reason=ReasonCode.INVALID_TARGET,
                        message="EXAMINE requires a target",
                    )
                return self.validate_examine(target, state)
            
            case ActionType.WAIT:
                return self.validate_wait(state)
            
            case _:
                return ActionValidation(
                    valid=False,
                    reason=ReasonCode.IMPOSSIBLE_ACTION,
                    message=f"Unknown action type: {action_type}",
                )
