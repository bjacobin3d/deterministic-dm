"""
FastAPI dependency injection providers.

Centralizes creation of shared resources like database sessions,
LLM clients, and game engine components.
"""

from functools import lru_cache
from typing import Annotated, Any
import json
from pathlib import Path

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from apps.api.config import Settings, get_settings
from apps.api.db.database import get_session
from apps.api.llm.client import LLMClient, OpenAIClient, GroqClient, MockLLMClient
from packages.engine.rules import RulesEngine, LocationData, NPCData
from packages.engine.pacing import PacingController, ClueDefinition
from packages.engine.resolver import Resolver
from packages.clues.graph import ClueGraph
from packages.clues.validation import ContradictionChecker


SessionDep = Annotated[AsyncSession, Depends(get_session)]
SettingsDep = Annotated[Settings, Depends(get_settings)]


def get_llm_client(settings: SettingsDep) -> LLMClient:
    """
    Get LLM client instance based on configured provider.
    
    Falls back to mock client if no API key is configured.
    """
    provider = settings.llm_provider
    
    if provider == "groq":
        if settings.groq_api_key:
            return GroqClient()
        return MockLLMClient()
    
    if provider == "openai":
        if settings.openai_api_key:
            return OpenAIClient()
        return MockLLMClient()
    
    return MockLLMClient()


LLMClientDep = Annotated[LLMClient, Depends(get_llm_client)]


@lru_cache
def load_campaign_data(campaign_id: str) -> dict[str, Any]:
    """
    Load campaign data from JSON files.
    
    Args:
        campaign_id: Campaign identifier (directory name).
        
    Returns:
        Combined campaign data.
    """
    campaign_path = Path(__file__).parent / "campaigns" / campaign_id
    
    data: dict[str, Any] = {}
    
    config_path = campaign_path / "config.json"
    if config_path.exists():
        with open(config_path) as f:
            data["config"] = json.load(f)
    
    locations_path = campaign_path / "locations.json"
    if locations_path.exists():
        with open(locations_path) as f:
            data["locations"] = json.load(f)
    
    npcs_path = campaign_path / "npcs.json"
    if npcs_path.exists():
        with open(npcs_path) as f:
            data["npcs"] = json.load(f)
    
    clues_path = campaign_path / "clues.json"
    if clues_path.exists():
        with open(clues_path) as f:
            data["clues"] = json.load(f)
    
    return data


def build_rules_engine(
    campaign_id: str,
    seed: int,
    turn_number: int = 0,
) -> RulesEngine:
    """
    Build a rules engine for a campaign.
    
    Args:
        campaign_id: Campaign to load.
        seed: RNG seed.
        turn_number: Current turn number.
        
    Returns:
        Configured RulesEngine.
    """
    campaign_data = load_campaign_data(campaign_id)
    
    locations: dict[str, LocationData] = {}
    for loc_data in campaign_data.get("locations", {}).get("locations", []):
        locations[loc_data["id"]] = LocationData(
            id=loc_data["id"],
            name=loc_data["name"],
            description=loc_data.get("description", ""),
            adjacent=loc_data.get("adjacent", []),
            locked=loc_data.get("locked", False),
            required_item=loc_data.get("required_item"),
            searchable_items=loc_data.get("searchable_items"),
            searchable_clues=loc_data.get("searchable_clues"),
        )
    
    npcs: dict[str, NPCData] = {}
    for npc_data in campaign_data.get("npcs", {}).get("npcs", []):
        npcs[npc_data["id"]] = NPCData(
            id=npc_data["id"],
            name=npc_data["name"],
            description=npc_data.get("description", ""),
            initial_location=npc_data.get("initial_location"),
        )
    
    return RulesEngine(
        locations=locations,
        npcs=npcs,
        seed=seed,
        turn_number=turn_number,
    )


def build_pacing_controller(campaign_id: str) -> PacingController:
    """
    Build a pacing controller for a campaign.
    
    Args:
        campaign_id: Campaign to load.
        
    Returns:
        Configured PacingController.
    """
    campaign_data = load_campaign_data(campaign_id)
    
    clue_definitions: dict[str, ClueDefinition] = {}
    for clue_data in campaign_data.get("clues", {}).get("clues", []):
        clue_definitions[clue_data["id"]] = ClueDefinition(
            id=clue_data["id"],
            name=clue_data["name"],
            description=clue_data.get("description", ""),
            min_tier=clue_data.get("min_tier", 1),
            location_id=clue_data.get("location_id"),
            required_item=clue_data.get("required_item"),
            required_npc=clue_data.get("required_npc"),
            required_flags=clue_data.get("required_flags"),
            tension_reward=clue_data.get("tension_reward", 5),
            triples=clue_data.get("triples"),
        )
    
    return PacingController(clue_definitions=clue_definitions)


def build_resolver(
    campaign_id: str,
    seed: int,
    turn_number: int = 0,
) -> Resolver:
    """
    Build a resolver with all components for a campaign.
    
    Args:
        campaign_id: Campaign to load.
        seed: RNG seed.
        turn_number: Current turn number.
        
    Returns:
        Configured Resolver.
    """
    rules_engine = build_rules_engine(campaign_id, seed, turn_number)
    pacing_controller = build_pacing_controller(campaign_id)
    return Resolver(rules_engine, pacing_controller)


def get_campaign_metadata(campaign_id: str) -> dict[str, Any]:
    """
    Get campaign metadata for UI display.
    
    Args:
        campaign_id: Campaign to query.
        
    Returns:
        Campaign config and available locations/NPCs.
    """
    campaign_data = load_campaign_data(campaign_id)
    
    locations = [
        loc["id"] for loc in campaign_data.get("locations", {}).get("locations", [])
    ]
    npcs = [
        npc["id"] for npc in campaign_data.get("npcs", {}).get("npcs", [])
    ]
    
    return {
        "config": campaign_data.get("config", {}),
        "location_ids": locations,
        "npc_ids": npcs,
    }
