"""
Action resolver that bridges planner intents with game state changes.

The resolver validates actions through the rules engine, computes outcomes,
and produces state patches that can be applied atomically.
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Any
from copy import deepcopy

from .world_state import WorldState
from .rules import RulesEngine, ActionType, ReasonCode, ActionValidation
from .pacing import PacingController, TensionEvent, ClueDefinition


class EventType(str, Enum):
    """Types of events that can occur during resolution."""

    MOVED = "MOVED"
    ITEM_FOUND = "ITEM_FOUND"
    CLUE_DISCOVERED = "CLUE_DISCOVERED"
    NPC_INTERACTION = "NPC_INTERACTION"
    CHECK_PASSED = "CHECK_PASSED"
    CHECK_FAILED = "CHECK_FAILED"
    ACTION_REJECTED = "ACTION_REJECTED"
    TIME_ADVANCED = "TIME_ADVANCED"
    FLAG_SET = "FLAG_SET"


@dataclass
class Event:
    """A discrete event that occurred during action resolution."""

    type: EventType
    description: str
    data: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """Serialize to dictionary."""
        return {
            "type": self.type.value,
            "description": self.description,
            "data": self.data,
        }


@dataclass
class StatePatch:
    """
    A set of changes to apply to world state.
    
    Captures all modifications in a structured format for
    debugging, logging, and potential rollback.
    """

    location_id: str | None = None
    inventory_add: list[str] = field(default_factory=list)
    inventory_remove: list[str] = field(default_factory=list)
    flags_set: dict[str, bool] = field(default_factory=dict)
    npc_trust_changes: dict[str, int] = field(default_factory=dict)
    npc_flags_set: dict[str, dict[str, bool]] = field(default_factory=dict)
    clues_discovered: list[str] = field(default_factory=list)
    tension_delta: int = 0
    time_advance: bool = False

    def is_empty(self) -> bool:
        """Check if patch contains no changes."""
        return (
            self.location_id is None
            and not self.inventory_add
            and not self.inventory_remove
            and not self.flags_set
            and not self.npc_trust_changes
            and not self.npc_flags_set
            and not self.clues_discovered
            and self.tension_delta == 0
            and not self.time_advance
        )

    def to_dict(self) -> dict[str, Any]:
        """Serialize to dictionary."""
        return {
            "location_id": self.location_id,
            "inventory_add": self.inventory_add,
            "inventory_remove": self.inventory_remove,
            "flags_set": self.flags_set,
            "npc_trust_changes": self.npc_trust_changes,
            "npc_flags_set": self.npc_flags_set,
            "clues_discovered": self.clues_discovered,
            "tension_delta": self.tension_delta,
            "time_advance": self.time_advance,
        }


@dataclass
class ResolveOutcome:
    """Complete result of resolving a player action."""

    accepted: bool
    reason_code: ReasonCode
    reason_message: str
    events: list[Event] = field(default_factory=list)
    state_patch: StatePatch = field(default_factory=StatePatch)
    new_clues: list[ClueDefinition] = field(default_factory=list)
    tension_delta: int = 0
    check_result: tuple[bool, int] | None = None

    def to_dict(self) -> dict[str, Any]:
        """Serialize to dictionary."""
        return {
            "accepted": self.accepted,
            "reason_code": self.reason_code.value,
            "reason_message": self.reason_message,
            "events": [e.to_dict() for e in self.events],
            "state_patch": self.state_patch.to_dict(),
            "new_clues": [
                {"id": c.id, "name": c.name, "description": c.description}
                for c in self.new_clues
            ],
            "tension_delta": self.tension_delta,
            "check_result": self.check_result,
        }


@dataclass
class PlanIntent:
    """Structured intent from the planner LLM."""

    player_intent: str
    action_type: ActionType
    target: str | None = None
    item: str | None = None
    approach: str = ""
    risk_level: str = "LOW"

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "PlanIntent":
        """Deserialize from dictionary."""
        return cls(
            player_intent=data.get("player_intent", ""),
            action_type=ActionType(data.get("action_type", "WAIT")),
            target=data.get("target"),
            item=data.get("item"),
            approach=data.get("approach", ""),
            risk_level=data.get("risk_level", "LOW"),
        )


class Resolver:
    """
    Resolves player intents into validated state changes.
    
    Acts as the central coordinator between the rules engine,
    pacing controller, and world state.
    """

    TIME_PROGRESSION = ["morning", "midday", "afternoon", "evening", "night"]

    def __init__(
        self,
        rules_engine: RulesEngine,
        pacing_controller: PacingController,
    ) -> None:
        """
        Initialize the resolver.
        
        Args:
            rules_engine: Engine for validating actions.
            pacing_controller: Controller for pacing logic.
        """
        self.rules = rules_engine
        self.pacing = pacing_controller

    def resolve(
        self,
        intent: PlanIntent,
        state: WorldState,
    ) -> ResolveOutcome:
        """
        Resolve a player intent against the current state.
        
        Args:
            intent: Structured intent from the planner.
            state: Current world state (will not be modified).
            
        Returns:
            ResolveOutcome with validation result and state patch.
        """
        validation = self.rules.validate_action(
            action_type=intent.action_type,
            target=intent.target,
            state=state,
            item=intent.item,
        )

        if not validation.valid:
            return ResolveOutcome(
                accepted=False,
                reason_code=validation.reason,
                reason_message=validation.message,
                events=[Event(
                    type=EventType.ACTION_REJECTED,
                    description=validation.message,
                    data={"action_type": intent.action_type.value, "target": intent.target},
                )],
            )

        check_result = None
        if validation.required_check:
            success, roll = self.rules.roll_check(
                validation.required_check,
                validation.difficulty,
                state,
            )
            check_result = (success, roll)
            
            if not success:
                return ResolveOutcome(
                    accepted=True,
                    reason_code=ReasonCode.FAILED_CHECK,
                    reason_message=f"Failed {validation.required_check} check (rolled {roll}, needed {validation.difficulty})",
                    events=[Event(
                        type=EventType.CHECK_FAILED,
                        description=f"Failed {validation.required_check} check",
                        data={
                            "stat": validation.required_check,
                            "roll": roll,
                            "difficulty": validation.difficulty,
                        },
                    )],
                    check_result=check_result,
                )

        return self._execute_action(intent, state, validation, check_result)

    def _execute_action(
        self,
        intent: PlanIntent,
        state: WorldState,
        validation: ActionValidation,
        check_result: tuple[bool, int] | None,
    ) -> ResolveOutcome:
        """Execute a validated action and generate state patch."""
        patch = StatePatch()
        events: list[Event] = []
        new_clues: list[ClueDefinition] = []

        if check_result:
            events.append(Event(
                type=EventType.CHECK_PASSED,
                description=f"Passed {validation.required_check} check",
                data={"roll": check_result[1], "difficulty": validation.difficulty},
            ))

        match intent.action_type:
            case ActionType.MOVE:
                patch.location_id = intent.target
                events.append(Event(
                    type=EventType.MOVED,
                    description=f"Moved to {intent.target}",
                    data={"from": state.location_id, "to": intent.target},
                ))

            case ActionType.SEARCH:
                search_key = f"searched_{state.location_id}"
                if intent.target:
                    search_key = f"searched_{state.location_id}_{intent.target}"
                patch.flags_set[search_key] = True

                location_id = state.location_id
                npcs_present = [
                    npc_id for npc_id, npc in state.npc_states.items()
                    if npc.location_id == location_id
                ]
                
                available_clues = self.pacing.get_available_clues(
                    location_id=location_id,
                    discovered=state.discovered_clues,
                    inventory=state.inventory,
                    flags=state.flags,
                    npc_present=npcs_present,
                )

                for clue in available_clues[:2]:
                    patch.clues_discovered.append(clue.id)
                    new_clues.append(clue)
                    tension_gain = self.pacing.calculate_discovery_tension(clue)
                    patch.tension_delta += tension_gain
                    events.append(Event(
                        type=EventType.CLUE_DISCOVERED,
                        description=f"Discovered: {clue.name}",
                        data={"clue_id": clue.id, "tension_gain": tension_gain},
                    ))

            case ActionType.TALK:
                npc_state = state.get_npc(intent.target) if intent.target else None
                if npc_state and not npc_state.met:
                    patch.npc_flags_set.setdefault(intent.target, {})["met"] = True
                    
                patch.npc_trust_changes[intent.target] = 5
                events.append(Event(
                    type=EventType.NPC_INTERACTION,
                    description=f"Spoke with {intent.target}",
                    data={"npc_id": intent.target, "trust_change": 5},
                ))
                
                patch.tension_delta += 2

            case ActionType.USE_ITEM:
                events.append(Event(
                    type=EventType.ITEM_FOUND,
                    description=f"Used {intent.item}",
                    data={"item": intent.item, "target": intent.target},
                ))

            case ActionType.EXAMINE:
                events.append(Event(
                    type=EventType.FLAG_SET,
                    description=f"Examined {intent.target}",
                    data={"target": intent.target},
                ))
                
                location_id = state.location_id
                npcs_present = [
                    npc_id for npc_id, npc in state.npc_states.items()
                    if npc.location_id == location_id
                ]
                
                available_clues = self.pacing.get_available_clues(
                    location_id=location_id,
                    discovered=state.discovered_clues,
                    inventory=state.inventory,
                    flags=state.flags,
                    npc_present=npcs_present,
                )
                
                for clue in available_clues[:1]:
                    patch.clues_discovered.append(clue.id)
                    new_clues.append(clue)
                    tension_gain = self.pacing.calculate_discovery_tension(clue)
                    patch.tension_delta += tension_gain
                    events.append(Event(
                        type=EventType.CLUE_DISCOVERED,
                        description=f"Discovered: {clue.name}",
                        data={"clue_id": clue.id, "tension_gain": tension_gain},
                    ))

            case ActionType.WAIT:
                patch.time_advance = True
                patch.tension_delta += 3
                events.append(Event(
                    type=EventType.TIME_ADVANCED,
                    description="Time passes",
                    data={},
                ))

        return ResolveOutcome(
            accepted=True,
            reason_code=ReasonCode.SUCCESS,
            reason_message=validation.message,
            events=events,
            state_patch=patch,
            new_clues=new_clues,
            tension_delta=patch.tension_delta,
            check_result=check_result,
        )

    def apply_patch(self, state: WorldState, patch: StatePatch) -> WorldState:
        """
        Apply a state patch to create a new world state.
        
        Args:
            state: Original state (not modified).
            patch: Changes to apply.
            
        Returns:
            New WorldState with changes applied.
        """
        new_state = WorldState.from_dict(state.to_dict())

        if patch.location_id:
            new_state.location_id = patch.location_id

        for item in patch.inventory_add:
            new_state.add_item(item)

        for item in patch.inventory_remove:
            new_state.remove_item(item)

        for flag, value in patch.flags_set.items():
            new_state.set_flag(flag, value)

        for npc_id, delta in patch.npc_trust_changes.items():
            npc = new_state.get_npc(npc_id)
            if npc:
                npc.modify_trust(delta)

        for npc_id, flags in patch.npc_flags_set.items():
            npc = new_state.get_npc(npc_id)
            if npc:
                for flag, value in flags.items():
                    if flag == "met":
                        npc.met = value
                    else:
                        npc.set_flag(flag, value)

        for clue_id in patch.clues_discovered:
            new_state.discover_clue(clue_id)

        if patch.tension_delta:
            new_state.pacing.add_tension(patch.tension_delta)

        if patch.time_advance:
            current_idx = self.TIME_PROGRESSION.index(new_state.time_of_day)
            next_idx = (current_idx + 1) % len(self.TIME_PROGRESSION)
            new_state.time_of_day = self.TIME_PROGRESSION[next_idx]

        return new_state
