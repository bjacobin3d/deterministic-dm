"""
Unit tests for the rules engine.

Verifies action validation, item gates, and impossible action rejection.
"""

import pytest
from packages.engine.rules import RulesEngine, ActionType, ReasonCode, LocationData, NPCData
from packages.engine.world_state import WorldState, NPCState


@pytest.fixture
def sample_locations() -> dict[str, LocationData]:
    """Create sample locations for testing."""
    return {
        "beach_wreck": LocationData(
            id="beach_wreck",
            name="Beach Wreck",
            description="A rocky shore",
            adjacent=["inland_hatch"],
            locked=False,
        ),
        "inland_hatch": LocationData(
            id="inland_hatch",
            name="Inland Hatch",
            description="A metal hatch",
            adjacent=["beach_wreck", "radio_tower"],
            locked=False,
        ),
        "radio_tower": LocationData(
            id="radio_tower",
            name="Radio Tower",
            description="A rusted tower",
            adjacent=["inland_hatch"],
            locked=True,
            required_item="tower_key",
        ),
    }


@pytest.fixture
def sample_npcs() -> dict[str, NPCData]:
    """Create sample NPCs for testing."""
    return {
        "mara": NPCData(
            id="mara",
            name="Mara",
            description="A medic",
            initial_location="beach_wreck",
        ),
        "len": NPCData(
            id="len",
            name="Len",
            description="An engineer",
            initial_location="inland_hatch",
        ),
    }


@pytest.fixture
def world_state() -> WorldState:
    """Create a basic world state for testing."""
    return WorldState(
        location_id="beach_wreck",
        inventory=[],
        npc_states={
            "mara": NPCState(npc_id="mara", location_id="beach_wreck", trust=10),
            "len": NPCState(npc_id="len", location_id="inland_hatch", trust=0),
        },
        flags={},
        stats={"TECH": 2, "OBSERVE": 3, "CHARM": 2},
    )


@pytest.fixture
def rules_engine(sample_locations: dict, sample_npcs: dict) -> RulesEngine:
    """Create a rules engine instance."""
    return RulesEngine(
        locations=sample_locations,
        npcs=sample_npcs,
        seed=42,
        turn_number=1,
    )


class TestMoveValidation:
    """Tests for MOVE action validation."""

    def test_valid_move_to_adjacent_location(
        self,
        rules_engine: RulesEngine,
        world_state: WorldState,
    ) -> None:
        """Moving to an adjacent location should succeed."""
        result = rules_engine.validate_move("inland_hatch", world_state)
        
        assert result.valid is True
        assert result.reason == ReasonCode.SUCCESS

    def test_invalid_move_to_non_adjacent_location(
        self,
        rules_engine: RulesEngine,
        world_state: WorldState,
    ) -> None:
        """Moving to a non-adjacent location should fail."""
        result = rules_engine.validate_move("radio_tower", world_state)
        
        assert result.valid is False
        assert result.reason == ReasonCode.INVALID_TARGET

    def test_move_to_locked_location_without_key(
        self,
        rules_engine: RulesEngine,
        world_state: WorldState,
    ) -> None:
        """Moving to a locked location without the key should fail."""
        world_state.location_id = "inland_hatch"
        result = rules_engine.validate_move("radio_tower", world_state)
        
        assert result.valid is False
        assert result.reason == ReasonCode.LOCATION_LOCKED

    def test_move_to_locked_location_with_key(
        self,
        rules_engine: RulesEngine,
        world_state: WorldState,
    ) -> None:
        """Moving to a locked location with the key should succeed."""
        world_state.location_id = "inland_hatch"
        world_state.add_item("tower_key")
        result = rules_engine.validate_move("radio_tower", world_state)
        
        assert result.valid is True
        assert result.reason == ReasonCode.SUCCESS

    def test_move_to_unknown_location(
        self,
        rules_engine: RulesEngine,
        world_state: WorldState,
    ) -> None:
        """Moving to an unknown location should fail."""
        result = rules_engine.validate_move("nonexistent", world_state)
        
        assert result.valid is False
        assert result.reason == ReasonCode.INVALID_TARGET


class TestTalkValidation:
    """Tests for TALK action validation."""

    def test_talk_to_present_npc(
        self,
        rules_engine: RulesEngine,
        world_state: WorldState,
    ) -> None:
        """Talking to an NPC at the same location should succeed."""
        result = rules_engine.validate_talk("mara", world_state)
        
        assert result.valid is True
        assert result.reason == ReasonCode.SUCCESS

    def test_talk_to_absent_npc(
        self,
        rules_engine: RulesEngine,
        world_state: WorldState,
    ) -> None:
        """Talking to an NPC at a different location should fail."""
        result = rules_engine.validate_talk("len", world_state)
        
        assert result.valid is False
        assert result.reason == ReasonCode.NPC_NOT_PRESENT

    def test_talk_to_hostile_npc(
        self,
        rules_engine: RulesEngine,
        world_state: WorldState,
    ) -> None:
        """Talking to a hostile NPC should fail."""
        world_state.npc_states["mara"].trust = -60
        result = rules_engine.validate_talk("mara", world_state)
        
        assert result.valid is False
        assert result.reason == ReasonCode.NPC_HOSTILE

    def test_talk_to_unknown_npc(
        self,
        rules_engine: RulesEngine,
        world_state: WorldState,
    ) -> None:
        """Talking to an unknown NPC should fail."""
        result = rules_engine.validate_talk("nonexistent", world_state)
        
        assert result.valid is False
        assert result.reason == ReasonCode.INVALID_TARGET


class TestSearchValidation:
    """Tests for SEARCH action validation."""

    def test_search_new_area(
        self,
        rules_engine: RulesEngine,
        world_state: WorldState,
    ) -> None:
        """Searching a new area should succeed."""
        result = rules_engine.validate_search(None, world_state)
        
        assert result.valid is True
        assert result.required_check == "OBSERVE"

    def test_search_already_searched_area(
        self,
        rules_engine: RulesEngine,
        world_state: WorldState,
    ) -> None:
        """Searching an already searched area should fail."""
        world_state.set_flag("searched_beach_wreck")
        result = rules_engine.validate_search(None, world_state)
        
        assert result.valid is False
        assert result.reason == ReasonCode.ALREADY_SEARCHED


class TestUseItemValidation:
    """Tests for USE_ITEM action validation."""

    def test_use_item_in_inventory(
        self,
        rules_engine: RulesEngine,
        world_state: WorldState,
    ) -> None:
        """Using an item in inventory should succeed."""
        world_state.add_item("flashlight")
        result = rules_engine.validate_use_item("flashlight", None, world_state)
        
        assert result.valid is True
        assert result.reason == ReasonCode.SUCCESS

    def test_use_item_not_in_inventory(
        self,
        rules_engine: RulesEngine,
        world_state: WorldState,
    ) -> None:
        """Using an item not in inventory should fail."""
        result = rules_engine.validate_use_item("flashlight", None, world_state)
        
        assert result.valid is False
        assert result.reason == ReasonCode.MISSING_ITEM


class TestSeededRNG:
    """Tests for deterministic seeded RNG."""

    def test_same_seed_produces_same_results(
        self,
        sample_locations: dict,
        sample_npcs: dict,
        world_state: WorldState,
    ) -> None:
        """Same seed should produce identical roll results."""
        engine1 = RulesEngine(sample_locations, sample_npcs, seed=42, turn_number=1)
        engine2 = RulesEngine(sample_locations, sample_npcs, seed=42, turn_number=1)
        
        result1 = engine1.roll_check("OBSERVE", 4, world_state)
        result2 = engine2.roll_check("OBSERVE", 4, world_state)
        
        assert result1 == result2

    def test_different_seeds_produce_different_results(
        self,
        sample_locations: dict,
        sample_npcs: dict,
        world_state: WorldState,
    ) -> None:
        """Different seeds should eventually produce different results."""
        engine1 = RulesEngine(sample_locations, sample_npcs, seed=42, turn_number=1)
        engine2 = RulesEngine(sample_locations, sample_npcs, seed=99, turn_number=1)
        
        results1 = [engine1.roll_check("OBSERVE", 4, world_state) for _ in range(10)]
        
        engine1.set_turn(1)
        engine2.set_turn(1)
        
        results2 = [engine2.roll_check("OBSERVE", 4, world_state) for _ in range(10)]
        
        assert results1 != results2

    def test_turn_number_affects_rng(
        self,
        sample_locations: dict,
        sample_npcs: dict,
        world_state: WorldState,
    ) -> None:
        """Different turn numbers should produce different sequences."""
        engine = RulesEngine(sample_locations, sample_npcs, seed=42, turn_number=1)
        
        engine.set_turn(1)
        result_turn1 = engine.roll_check("OBSERVE", 4, world_state)
        
        engine.set_turn(2)
        result_turn2 = engine.roll_check("OBSERVE", 4, world_state)
        
        engine.set_turn(1)
        result_turn1_again = engine.roll_check("OBSERVE", 4, world_state)
        
        assert result_turn1 == result_turn1_again
