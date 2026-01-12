"""
Pydantic schemas for LLM communication.

Defines the structured data formats used for tool contracts between
the application and LLM providers.
"""

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class ActionType(str, Enum):
    """Valid player action types."""

    MOVE = "MOVE"
    SEARCH = "SEARCH"
    TALK = "TALK"
    USE_ITEM = "USE_ITEM"
    EXAMINE = "EXAMINE"
    WAIT = "WAIT"


class RiskLevel(str, Enum):
    """Perceived risk level of an action."""

    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"


class NarrationTone(str, Enum):
    """Narrative tone settings."""

    NEUTRAL = "NEUTRAL"
    TENSE = "TENSE"
    MYSTERIOUS = "MYSTERIOUS"
    URGENT = "URGENT"
    CALM = "CALM"


class NarrationVerbosity(str, Enum):
    """Narration length preferences."""

    BRIEF = "BRIEF"
    STANDARD = "STANDARD"
    DETAILED = "DETAILED"


class PlanIntent(BaseModel):
    """
    Structured output from the planner LLM.
    
    Represents the LLM's interpretation of what the player wants to do
    and how they want to do it.
    """

    player_intent: str = Field(
        description="Natural language summary of what the player is trying to accomplish"
    )
    action_type: ActionType = Field(
        description="The classified action type"
    )
    target: str | None = Field(
        default=None,
        description="Target of the action (location_id, npc_id, or object name)"
    )
    item: str | None = Field(
        default=None,
        description="Item to use (for USE_ITEM actions)"
    )
    approach: str = Field(
        default="",
        description="How the player is approaching the action (careful, aggressive, etc.)"
    )
    risk_level: RiskLevel = Field(
        default=RiskLevel.LOW,
        description="Assessed risk level of the action"
    )

    class Config:
        json_schema_extra = {
            "example": {
                "player_intent": "The player wants to search the beach for clues",
                "action_type": "SEARCH",
                "target": "beach_wreck",
                "item": None,
                "approach": "methodical and thorough",
                "risk_level": "LOW"
            }
        }


class EventData(BaseModel):
    """Event information for narration context."""

    type: str = Field(description="Type of event")
    description: str = Field(description="Human-readable event description")
    data: dict[str, Any] = Field(default_factory=dict)


class NarrationStyle(BaseModel):
    """Style parameters for the narrator."""

    tone: NarrationTone = Field(default=NarrationTone.NEUTRAL)
    verbosity: NarrationVerbosity = Field(default=NarrationVerbosity.STANDARD)
    tense: str = Field(default="past")
    pov: str = Field(default="second_person")


class NarrationRequest(BaseModel):
    """
    Input to the narrator LLM.
    
    Contains everything the narrator needs to generate grounded prose
    about what happened during the turn.
    """

    player_input: str = Field(
        default="",
        description="The exact text the player typed"
    )
    outcome_summary: str = Field(
        description="Brief summary of what happened (success/failure)"
    )
    action_type: ActionType = Field(
        description="The action that was attempted"
    )
    target: str | None = Field(
        default=None,
        description="What the action was directed at"
    )
    events: list[EventData] = Field(
        default_factory=list,
        description="Sequence of events that occurred"
    )
    allowed_facts: list[str] = Field(
        default_factory=list,
        description="Facts the narrator may mention"
    )
    forbidden_topics: list[str] = Field(
        default_factory=list,
        description="Information the narrator must not reveal"
    )
    style: NarrationStyle = Field(
        default_factory=NarrationStyle,
        description="Style parameters for the response"
    )
    location_name: str = Field(
        default="",
        description="Current location for scene setting"
    )
    time_of_day: str = Field(
        default="",
        description="Current time of day"
    )
    npcs_present: list[str] = Field(
        default_factory=list,
        description="Names of NPCs at the current location"
    )
    recent_narration: list[str] = Field(
        default_factory=list,
        description="Recent narration from previous turns for story continuity"
    )


class StateDiffEntry(BaseModel):
    """A single change in state."""

    field: str
    old_value: Any
    new_value: Any


class ClueInfo(BaseModel):
    """Information about a discovered clue."""

    id: str
    name: str
    description: str
    triples: list[dict[str, Any]] = Field(default_factory=list)


class ContradictionInfo(BaseModel):
    """Information about a detected contradiction."""

    subject: str
    predicate: str
    existing_value: Any
    new_value: Any
    resolution: str


class InspectorPayload(BaseModel):
    """
    Data payload for the inspector UI.
    
    Contains all debugging and transparency information for a turn.
    """

    planner_output: dict[str, Any] = Field(
        default_factory=dict,
        description="Raw planner LLM output"
    )
    engine_decision: dict[str, Any] = Field(
        default_factory=dict,
        description="Engine resolution outcome"
    )
    state_diff: list[StateDiffEntry] = Field(
        default_factory=list,
        description="Changes made to state"
    )
    new_clues: list[ClueInfo] = Field(
        default_factory=list,
        description="Clues discovered this turn"
    )
    contradictions: list[ContradictionInfo] = Field(
        default_factory=list,
        description="Any contradictions detected"
    )
    tension: int = Field(default=0, description="Current tension level")
    tier: int = Field(default=1, description="Current pacing tier")
    narrator_request: dict[str, Any] = Field(
        default_factory=dict,
        description="Request sent to narrator"
    )


class TurnRequest(BaseModel):
    """Request to process a player turn."""

    player_input: str = Field(
        min_length=1,
        max_length=1000,
        description="Player's text input"
    )


class TurnResponse(BaseModel):
    """Response from processing a turn."""

    narration: str = Field(description="Narrator's prose response")
    inspector: InspectorPayload = Field(description="Inspector debugging data")
    turn_number: int = Field(description="The turn number that was processed")


class RunCreate(BaseModel):
    """Request to create a new game run."""

    campaign_id: str = Field(
        default="isle_of_echoes",
        description="Campaign to play"
    )
    seed: int | None = Field(
        default=None,
        description="RNG seed (random if not provided)"
    )


class RunResponse(BaseModel):
    """Response containing run information."""

    id: str
    campaign_id: str
    seed: int
    turn_count: int
    is_complete: bool
    current_state: dict[str, Any]
    created_at: str
