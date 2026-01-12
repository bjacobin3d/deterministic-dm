"""
Game API routes for run management and turn processing.

Handles the full gameplay loop from run creation through turn resolution.
"""

import random
from typing import Any
from uuid import UUID

import structlog
from fastapi import APIRouter, HTTPException, status
from sqlmodel import select

from apps.api.db.models import Run, Turn, EventLog
from apps.api.dependencies import (
    SessionDep,
    LLMClientDep,
    SettingsDep,
    build_resolver,
    get_campaign_metadata,
    load_campaign_data,
)
from apps.api.llm.client import Message
from apps.api.llm.prompts import PlannerPrompt, NarratorPrompt
from apps.api.llm.schemas import (
    PlanIntent,
    NarrationRequest,
    NarrationStyle,
    NarrationTone,
    NarrationVerbosity,
    EventData,
    TurnRequest,
    TurnResponse,
    InspectorPayload,
    StateDiffEntry,
    ClueInfo,
    ContradictionInfo,
    RunCreate,
    RunResponse,
)
from packages.engine.world_state import WorldState, NPCState
from packages.engine.resolver import PlanIntent as EnginePlanIntent, ResolveOutcome
from packages.clues.graph import ClueGraph, Triple, ClueKind
from packages.clues.validation import ContradictionChecker

logger = structlog.get_logger()
router = APIRouter(prefix="/runs", tags=["game"])


def build_initial_state(campaign_id: str) -> WorldState:
    """Build initial world state from campaign data."""
    campaign_data = load_campaign_data(campaign_id)
    config = campaign_data.get("config", {})
    
    npc_states: dict[str, NPCState] = {}
    for npc_data in campaign_data.get("npcs", {}).get("npcs", []):
        npc_states[npc_data["id"]] = NPCState(
            npc_id=npc_data["id"],
            trust=npc_data.get("initial_trust", 0),
            location_id=npc_data.get("initial_location"),
            met=False,
        )
    
    return WorldState(
        location_id=config.get("starting_location", "beach_wreck"),
        inventory=[],
        npc_states=npc_states,
        flags={},
        stats=config.get("starting_stats", {"TECH": 2, "OBSERVE": 2, "CHARM": 2}),
        discovered_clues=[],
        time_of_day="morning",
    )


def compute_state_diff(before: dict, after: dict) -> list[StateDiffEntry]:
    """Compute differences between two state dictionaries."""
    diffs = []
    
    all_keys = set(before.keys()) | set(after.keys())
    for key in all_keys:
        old_val = before.get(key)
        new_val = after.get(key)
        if old_val != new_val:
            diffs.append(StateDiffEntry(
                field=key,
                old_value=old_val,
                new_value=new_val,
            ))
    
    return diffs


@router.post("", response_model=RunResponse, status_code=status.HTTP_201_CREATED)
async def create_run(
    request: RunCreate,
    session: SessionDep,
    settings: SettingsDep,
) -> RunResponse:
    """Create a new game run."""
    seed = request.seed or settings.run_seed_override or random.randint(1, 1_000_000)
    
    initial_state = build_initial_state(request.campaign_id)
    
    run = Run(
        campaign_id=request.campaign_id,
        seed=seed,
        current_state=initial_state.to_dict(),
        turn_count=0,
        is_complete=False,
    )
    
    session.add(run)
    await session.commit()
    await session.refresh(run)
    
    logger.info("run_created", run_id=str(run.id), campaign=request.campaign_id, seed=seed)
    
    return RunResponse(
        id=str(run.id),
        campaign_id=run.campaign_id,
        seed=run.seed,
        turn_count=run.turn_count,
        is_complete=run.is_complete,
        current_state=run.current_state,
        created_at=run.created_at.isoformat(),
    )


@router.get("/{run_id}", response_model=RunResponse)
async def get_run(run_id: UUID, session: SessionDep) -> RunResponse:
    """Get a run by ID."""
    run = await session.get(Run, run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")
    
    return RunResponse(
        id=str(run.id),
        campaign_id=run.campaign_id,
        seed=run.seed,
        turn_count=run.turn_count,
        is_complete=run.is_complete,
        current_state=run.current_state,
        created_at=run.created_at.isoformat(),
    )


@router.post("/{run_id}/turns", response_model=TurnResponse)
async def submit_turn(
    run_id: UUID,
    request: TurnRequest,
    session: SessionDep,
    llm: LLMClientDep,
    settings: SettingsDep,
) -> TurnResponse:
    """
    Process a player turn.
    
    This is the main gameplay endpoint that:
    1. Calls the planner LLM to interpret player input
    2. Resolves the action through the rules engine
    3. Updates the clue graph
    4. Calls the narrator LLM for prose response
    5. Saves all state and returns inspector data
    """
    run = await session.get(Run, run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")
    
    if run.is_complete:
        raise HTTPException(status_code=400, detail="Run is already complete")
    
    state_before = WorldState.from_dict(run.current_state)
    turn_number = run.turn_count + 1
    
    # Fetch recent narrations for story continuity
    recent_turns_stmt = (
        select(Turn)
        .where(Turn.run_id == run_id)
        .order_by(Turn.turn_number.desc())
        .limit(3)
    )
    recent_turns_result = await session.execute(recent_turns_stmt)
    recent_turns = list(recent_turns_result.scalars().all())
    recent_narrations = [t.narrator_response for t in reversed(recent_turns) if t.narrator_response]
    
    campaign_meta = get_campaign_metadata(run.campaign_id)
    
    planner_messages = PlannerPrompt.build_messages(
        player_input=request.player_input,
        state_summary=state_before.get_summary(),
        locations=campaign_meta["location_ids"],
        npcs=campaign_meta["npc_ids"],
    )
    
    try:
        plan_intent = await llm.structured_completion(
            messages=[Message(role=m["role"], content=m["content"]) for m in planner_messages],
            response_schema=PlanIntent,
        )
    except Exception as e:
        logger.error("planner_failed", error=str(e))
        plan_intent = PlanIntent(
            player_intent=request.player_input,
            action_type="WAIT",
            approach="Unable to interpret action",
        )
    
    engine_intent = EnginePlanIntent(
        player_intent=plan_intent.player_intent,
        action_type=plan_intent.action_type,
        target=plan_intent.target,
        item=plan_intent.item,
        approach=plan_intent.approach,
        risk_level=plan_intent.risk_level.value,
    )
    
    resolver = build_resolver(run.campaign_id, run.seed, turn_number)
    outcome = resolver.resolve(engine_intent, state_before)
    
    clue_graph = ClueGraph()
    contradictions: list[ContradictionInfo] = []
    checker = ContradictionChecker(clue_graph)
    
    for clue in outcome.new_clues:
        if clue.triples:
            for triple_data in clue.triples:
                triple = Triple(
                    subject=triple_data["subject"],
                    predicate=triple_data["predicate"],
                    object=triple_data["object"],
                    source=clue.id,
                    confidence=triple_data.get("confidence", 1.0),
                    kind=ClueKind(triple_data.get("kind", "FACT")),
                )
                result = checker.validate_and_add(triple)
                
                if result.conflicting_triples:
                    for conflict in result.conflicting_triples:
                        contradictions.append(ContradictionInfo(
                            subject=triple.subject,
                            predicate=triple.predicate,
                            existing_value=conflict.object,
                            new_value=triple.object,
                            resolution=result.resolution.value,
                        ))
    
    if outcome.accepted:
        state_after = resolver.apply_patch(state_before, outcome.state_patch)
    else:
        state_after = state_before
    
    location_names = {
        loc["id"]: loc["name"]
        for loc in load_campaign_data(run.campaign_id).get("locations", {}).get("locations", [])
    }
    current_location_name = location_names.get(state_after.location_id, state_after.location_id)
    
    tension_tier = state_after.pacing.tier
    tone = (
        NarrationTone.TENSE if tension_tier >= 2
        else NarrationTone.MYSTERIOUS if outcome.accepted
        else NarrationTone.NEUTRAL
    )
    
    # Get NPCs at current location
    npcs_at_location = [
        npc_id.replace("_", " ").title()
        for npc_id, npc in state_after.npc_states.items()
        if npc.location_id == state_after.location_id
    ]
    
    narration_request = NarrationRequest(
        player_input=request.player_input,
        outcome_summary="Success" if outcome.accepted and outcome.reason_code.value == "SUCCESS" else f"Failed: {outcome.reason_message}",
        action_type=plan_intent.action_type,
        target=plan_intent.target,
        events=[
            EventData(type=e.type.value, description=e.description, data=e.data)
            for e in outcome.events
        ],
        allowed_facts=clue_graph.get_summary_for_narrator(),
        forbidden_topics=[],
        style=NarrationStyle(
            tone=tone,
            verbosity=NarrationVerbosity.STANDARD,
        ),
        location_name=current_location_name,
        time_of_day=state_after.time_of_day,
        npcs_present=npcs_at_location,
        recent_narration=recent_narrations,
    )
    
    narrator_messages = NarratorPrompt.build_messages(narration_request)
    
    try:
        narration = await llm.completion(
            messages=[Message(role=m["role"], content=m["content"]) for m in narrator_messages],
        )
    except Exception as e:
        logger.error("narrator_failed", error=str(e))
        narration = NarratorPrompt.get_fallback_narration(
            plan_intent.action_type,
            outcome.accepted,
            plan_intent.target,
        )
    
    run.current_state = state_after.to_dict()
    run.turn_count = turn_number
    run.updated_at = run.updated_at.__class__.utcnow()
    
    turn = Turn(
        run_id=run.id,
        turn_number=turn_number,
        player_input=request.player_input,
        planner_request={"messages": planner_messages},
        planner_response=plan_intent.model_dump(),
        engine_decision=outcome.to_dict(),
        narrator_request=narration_request.model_dump(),
        narrator_response=narration,
        state_before=state_before.to_dict(),
        state_after=state_after.to_dict(),
    )
    
    session.add(turn)
    
    for event in outcome.events:
        event_log = EventLog(
            turn_id=turn.id,
            event_type=event.type.value,
            payload=event.data,
        )
        session.add(event_log)
    
    await session.commit()
    
    logger.info(
        "turn_processed",
        run_id=str(run_id),
        turn=turn_number,
        action=plan_intent.action_type.value,
        accepted=outcome.accepted,
    )
    
    state_diff = compute_state_diff(state_before.to_dict(), state_after.to_dict())
    
    inspector = InspectorPayload(
        planner_output=plan_intent.model_dump(),
        engine_decision=outcome.to_dict(),
        state_diff=state_diff,
        new_clues=[
            ClueInfo(
                id=c.id,
                name=c.name,
                description=c.description,
                triples=c.triples or [],
            )
            for c in outcome.new_clues
        ],
        contradictions=contradictions,
        tension=state_after.pacing.tension,
        tier=state_after.pacing.tier,
        narrator_request=narration_request.model_dump(),
    )
    
    return TurnResponse(
        narration=narration,
        inspector=inspector,
        turn_number=turn_number,
    )


@router.get("/{run_id}/turns")
async def get_turns(run_id: UUID, session: SessionDep) -> list[dict[str, Any]]:
    """Get all turns for a run."""
    run = await session.get(Run, run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")
    
    statement = select(Turn).where(Turn.run_id == run_id).order_by(Turn.turn_number)
    result = await session.execute(statement)
    turns = result.scalars().all()
    
    return [
        {
            "turn_number": t.turn_number,
            "player_input": t.player_input,
            "narrator_response": t.narrator_response,
            "created_at": t.created_at.isoformat(),
        }
        for t in turns
    ]


@router.get("/{run_id}/turns/{turn_number}")
async def get_turn(run_id: UUID, turn_number: int, session: SessionDep) -> dict[str, Any]:
    """Get detailed information about a specific turn."""
    statement = (
        select(Turn)
        .where(Turn.run_id == run_id, Turn.turn_number == turn_number)
    )
    result = await session.execute(statement)
    turn = result.scalar_one_or_none()
    
    if not turn:
        raise HTTPException(status_code=404, detail="Turn not found")
    
    return {
        "turn_number": turn.turn_number,
        "player_input": turn.player_input,
        "planner_response": turn.planner_response,
        "engine_decision": turn.engine_decision,
        "narrator_response": turn.narrator_response,
        "state_before": turn.state_before,
        "state_after": turn.state_after,
        "created_at": turn.created_at.isoformat(),
    }


@router.get("/{run_id}/clues")
async def get_clues(run_id: UUID, session: SessionDep) -> dict[str, Any]:
    """Get discovered clues for a run."""
    run = await session.get(Run, run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")
    
    state = WorldState.from_dict(run.current_state)
    campaign_data = load_campaign_data(run.campaign_id)
    clues_data = campaign_data.get("clues", {}).get("clues", [])
    
    discovered = []
    for clue_data in clues_data:
        if clue_data["id"] in state.discovered_clues:
            discovered.append({
                "id": clue_data["id"],
                "name": clue_data["name"],
                "description": clue_data.get("description", ""),
                "triples": clue_data.get("triples", []),
            })
    
    return {
        "discovered": discovered,
        "total_clues": len(clues_data),
        "discovered_count": len(discovered),
    }


@router.get("/{run_id}/inspector")
async def get_inspector(run_id: UUID, session: SessionDep) -> dict[str, Any]:
    """Get full inspector state for the current run."""
    run = await session.get(Run, run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")
    
    state = WorldState.from_dict(run.current_state)
    
    statement = (
        select(Turn)
        .where(Turn.run_id == run_id)
        .order_by(Turn.turn_number.desc())
        .limit(1)
    )
    result = await session.execute(statement)
    last_turn = result.scalar_one_or_none()
    
    return {
        "current_state": state.to_dict(),
        "state_summary": state.get_summary(),
        "pacing": {
            "tension": state.pacing.tension,
            "tier": state.pacing.tier,
        },
        "last_turn": {
            "turn_number": last_turn.turn_number if last_turn else 0,
            "engine_decision": last_turn.engine_decision if last_turn else None,
            "planner_response": last_turn.planner_response if last_turn else None,
        },
        "discovered_clues": state.discovered_clues,
    }
