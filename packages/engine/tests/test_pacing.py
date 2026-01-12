"""
Unit tests for the pacing controller.

Verifies tension accumulation, tier transitions, and clue gating.
"""

import pytest
from packages.engine.pacing import PacingController, ClueDefinition, TensionEvent
from packages.engine.world_state import PacingState


@pytest.fixture
def sample_clues() -> dict[str, ClueDefinition]:
    """Create sample clue definitions for testing."""
    return {
        "tier1_clue": ClueDefinition(
            id="tier1_clue",
            name="Surface Clue",
            description="An early discovery",
            min_tier=1,
            location_id="beach_wreck",
            tension_reward=5,
        ),
        "tier2_clue": ClueDefinition(
            id="tier2_clue",
            name="Deeper Clue",
            description="A mid-game discovery",
            min_tier=2,
            location_id="beach_wreck",
            tension_reward=10,
        ),
        "tier3_clue": ClueDefinition(
            id="tier3_clue",
            name="Key Revelation",
            description="An endgame discovery",
            min_tier=3,
            location_id="beach_wreck",
            tension_reward=15,
        ),
        "npc_clue": ClueDefinition(
            id="npc_clue",
            name="NPC Clue",
            description="Requires talking to an NPC",
            min_tier=1,
            required_npc="mara",
            tension_reward=8,
        ),
        "flagged_clue": ClueDefinition(
            id="flagged_clue",
            name="Flagged Clue",
            description="Requires a flag to be set",
            min_tier=2,
            required_flags=["talked_to_mara"],
            tension_reward=10,
        ),
    }


@pytest.fixture
def pacing_controller(sample_clues: dict) -> PacingController:
    """Create a pacing controller instance."""
    return PacingController(clue_definitions=sample_clues)


class TestPacingState:
    """Tests for PacingState basic functionality."""

    def test_initial_state(self) -> None:
        """Initial state should be tier 1 with 0 tension."""
        state = PacingState()
        
        assert state.tension == 0
        assert state.tier == 1

    def test_tier_1_threshold(self) -> None:
        """Tier should remain 1 below threshold."""
        state = PacingState(tension=33)
        
        assert state.tier == 1

    def test_tier_2_threshold(self) -> None:
        """Tier should be 2 at or above 34 tension."""
        state = PacingState(tension=34)
        
        assert state.tier == 2

    def test_tier_3_threshold(self) -> None:
        """Tier should be 3 at or above 67 tension."""
        state = PacingState(tension=67)
        
        assert state.tier == 3

    def test_tension_clamping_max(self) -> None:
        """Tension should not exceed 100."""
        state = PacingState(tension=90)
        state.add_tension(50)
        
        assert state.tension == 100

    def test_tension_clamping_min(self) -> None:
        """Tension should not go below 0."""
        state = PacingState(tension=10)
        state.add_tension(-50)
        
        assert state.tension == 0

    def test_add_tension_updates_tier(self) -> None:
        """Adding tension should update tier accordingly."""
        state = PacingState(tension=30)
        state.add_tension(10)
        
        assert state.tension == 40
        assert state.tier == 2


class TestTensionEvents:
    """Tests for tension event application."""

    def test_clue_discovered_event(
        self,
        pacing_controller: PacingController,
    ) -> None:
        """Clue discovery should increase tension."""
        initial = pacing_controller.state.tension
        pacing_controller.apply_event(TensionEvent.CLUE_DISCOVERED)
        
        assert pacing_controller.state.tension > initial

    def test_time_passed_event(
        self,
        pacing_controller: PacingController,
    ) -> None:
        """Time passing should slightly increase tension."""
        initial = pacing_controller.state.tension
        pacing_controller.apply_event(TensionEvent.TIME_PASSED)
        
        assert pacing_controller.state.tension == initial + 3

    def test_custom_modifier(
        self,
        pacing_controller: PacingController,
    ) -> None:
        """Custom modifier should override default."""
        initial = pacing_controller.state.tension
        pacing_controller.apply_event(TensionEvent.CLUE_DISCOVERED, modifier=25)
        
        assert pacing_controller.state.tension == initial + 25

    def test_tier_change_detection(
        self,
        pacing_controller: PacingController,
    ) -> None:
        """Tier changes should be detected and reported."""
        pacing_controller.state.tension = 30
        _, tier_change = pacing_controller.apply_event(
            TensionEvent.DANGER_ENCOUNTERED
        )
        
        assert tier_change == 2


class TestClueGating:
    """Tests for clue availability based on tier."""

    def test_tier1_clues_available_initially(
        self,
        pacing_controller: PacingController,
    ) -> None:
        """Tier 1 clues should be available at start."""
        available = pacing_controller.get_available_clues(
            location_id="beach_wreck",
            discovered=[],
            inventory=[],
            flags={},
        )
        
        clue_ids = [c.id for c in available]
        assert "tier1_clue" in clue_ids

    def test_tier2_clues_blocked_at_tier1(
        self,
        pacing_controller: PacingController,
    ) -> None:
        """Tier 2 clues should be blocked at tier 1."""
        available = pacing_controller.get_available_clues(
            location_id="beach_wreck",
            discovered=[],
            inventory=[],
            flags={},
        )
        
        clue_ids = [c.id for c in available]
        assert "tier2_clue" not in clue_ids

    def test_tier2_clues_available_at_tier2(
        self,
        pacing_controller: PacingController,
    ) -> None:
        """Tier 2 clues should be available at tier 2."""
        pacing_controller.state.tension = 50
        pacing_controller.state._update_tier()
        
        available = pacing_controller.get_available_clues(
            location_id="beach_wreck",
            discovered=[],
            inventory=[],
            flags={},
        )
        
        clue_ids = [c.id for c in available]
        assert "tier2_clue" in clue_ids

    def test_discovered_clues_excluded(
        self,
        pacing_controller: PacingController,
    ) -> None:
        """Already discovered clues should not be available."""
        available = pacing_controller.get_available_clues(
            location_id="beach_wreck",
            discovered=["tier1_clue"],
            inventory=[],
            flags={},
        )
        
        clue_ids = [c.id for c in available]
        assert "tier1_clue" not in clue_ids

    def test_location_requirement(
        self,
        pacing_controller: PacingController,
    ) -> None:
        """Clues should only be available at correct location."""
        available = pacing_controller.get_available_clues(
            location_id="inland_hatch",
            discovered=[],
            inventory=[],
            flags={},
        )
        
        clue_ids = [c.id for c in available]
        assert "tier1_clue" not in clue_ids

    def test_npc_requirement(
        self,
        pacing_controller: PacingController,
    ) -> None:
        """Clues with NPC requirements need NPC present."""
        available_without = pacing_controller.get_available_clues(
            location_id="beach_wreck",
            discovered=[],
            inventory=[],
            flags={},
            npc_present=[],
        )
        
        available_with = pacing_controller.get_available_clues(
            location_id="beach_wreck",
            discovered=[],
            inventory=[],
            flags={},
            npc_present=["mara"],
        )
        
        ids_without = [c.id for c in available_without]
        ids_with = [c.id for c in available_with]
        
        assert "npc_clue" not in ids_without
        assert "npc_clue" in ids_with

    def test_flag_requirement(
        self,
        pacing_controller: PacingController,
    ) -> None:
        """Clues with flag requirements need flags set."""
        pacing_controller.state.tension = 50
        pacing_controller.state._update_tier()
        
        available_without = pacing_controller.get_available_clues(
            location_id="beach_wreck",
            discovered=[],
            inventory=[],
            flags={},
        )
        
        available_with = pacing_controller.get_available_clues(
            location_id="beach_wreck",
            discovered=[],
            inventory=[],
            flags={"talked_to_mara": True},
        )
        
        ids_without = [c.id for c in available_without]
        ids_with = [c.id for c in available_with]
        
        assert "flagged_clue" not in ids_without
        assert "flagged_clue" in ids_with


class TestTensionRewards:
    """Tests for clue discovery tension rewards."""

    def test_base_tension_reward(
        self,
        pacing_controller: PacingController,
    ) -> None:
        """Clue should provide its base tension reward."""
        clue = pacing_controller.get_clue_by_id("tier1_clue")
        assert clue is not None
        
        reward = pacing_controller.calculate_discovery_tension(clue)
        
        assert reward >= clue.tension_reward

    def test_tier_bonus(
        self,
        pacing_controller: PacingController,
    ) -> None:
        """Higher tier clues should provide bonus tension."""
        tier1_clue = pacing_controller.get_clue_by_id("tier1_clue")
        tier3_clue = pacing_controller.get_clue_by_id("tier3_clue")
        
        assert tier1_clue is not None
        assert tier3_clue is not None
        
        reward1 = pacing_controller.calculate_discovery_tension(tier1_clue)
        reward3 = pacing_controller.calculate_discovery_tension(tier3_clue)
        
        assert reward3 > reward1
