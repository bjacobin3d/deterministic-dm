"""
Database models for game state persistence.

Uses SQLModel for combined Pydantic validation and SQLAlchemy ORM functionality.
"""

from datetime import datetime
from typing import Any
from uuid import UUID, uuid4

from sqlmodel import Column, Field, Relationship, SQLModel
from sqlalchemy import JSON


class Run(SQLModel, table=True):
    """
    Represents a single playthrough of a campaign.
    
    Stores the current game state and metadata about the run.
    """

    __tablename__ = "runs"

    id: UUID = Field(default_factory=uuid4, primary_key=True)
    campaign_id: str = Field(index=True, description="Campaign being played")
    seed: int = Field(description="RNG seed for deterministic replay")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    
    current_state: dict[str, Any] = Field(
        default_factory=dict,
        sa_column=Column(JSON),
        description="Current world state as JSON",
    )
    
    turn_count: int = Field(default=0, description="Number of turns taken")
    is_complete: bool = Field(default=False, description="Whether the run has ended")

    turns: list["Turn"] = Relationship(back_populates="run")


class Turn(SQLModel, table=True):
    """
    Records a single turn in a game run.
    
    Captures all data needed for debugging and replay: player input,
    planner output, engine decision, and narrator response.
    """

    __tablename__ = "turns"

    id: UUID = Field(default_factory=uuid4, primary_key=True)
    run_id: UUID = Field(foreign_key="runs.id", index=True)
    turn_number: int = Field(description="Sequential turn number within run")
    created_at: datetime = Field(default_factory=datetime.utcnow)

    player_input: str = Field(description="Raw player input text")
    
    planner_request: dict[str, Any] = Field(
        default_factory=dict,
        sa_column=Column(JSON),
        description="Request sent to planner LLM",
    )
    planner_response: dict[str, Any] = Field(
        default_factory=dict,
        sa_column=Column(JSON),
        description="Structured response from planner LLM",
    )
    
    engine_decision: dict[str, Any] = Field(
        default_factory=dict,
        sa_column=Column(JSON),
        description="Engine resolution outcome",
    )
    
    narrator_request: dict[str, Any] = Field(
        default_factory=dict,
        sa_column=Column(JSON),
        description="Request sent to narrator LLM",
    )
    narrator_response: str = Field(default="", description="Narration text from LLM")
    
    state_before: dict[str, Any] = Field(
        default_factory=dict,
        sa_column=Column(JSON),
        description="World state before this turn",
    )
    state_after: dict[str, Any] = Field(
        default_factory=dict,
        sa_column=Column(JSON),
        description="World state after this turn",
    )

    run: Run = Relationship(back_populates="turns")
    events: list["EventLog"] = Relationship(back_populates="turn")


class EventLog(SQLModel, table=True):
    """
    Granular event logging for debugging and observability.
    
    Records individual events that occur during turn processing.
    """

    __tablename__ = "event_logs"

    id: UUID = Field(default_factory=uuid4, primary_key=True)
    turn_id: UUID = Field(foreign_key="turns.id", index=True)
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    
    event_type: str = Field(
        index=True,
        description="Type of event (e.g., 'clue_discovered', 'action_rejected')",
    )
    payload: dict[str, Any] = Field(
        default_factory=dict,
        sa_column=Column(JSON),
        description="Event-specific data",
    )

    turn: Turn = Relationship(back_populates="events")
