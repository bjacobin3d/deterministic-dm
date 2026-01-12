"""
Unit tests for the clue graph.

Verifies triple storage, retrieval, and querying functionality.
"""

import pytest
from packages.clues.graph import ClueGraph, Triple, ClueKind


@pytest.fixture
def empty_graph() -> ClueGraph:
    """Create an empty clue graph."""
    return ClueGraph()


@pytest.fixture
def populated_graph() -> ClueGraph:
    """Create a graph with some triples."""
    graph = ClueGraph()
    
    graph.add_triple(Triple(
        subject="DockLog",
        predicate="timestamp",
        object="03:17",
        source="dock_log",
        confidence=1.0,
        kind=ClueKind.FACT,
    ))
    
    graph.add_triple(Triple(
        subject="Idol",
        predicate="has_symbol",
        object="octagon",
        source="octagon_idol",
        confidence=1.0,
        kind=ClueKind.FACT,
    ))
    
    graph.add_triple(Triple(
        subject="Mara",
        predicate="alibi",
        object="with Len 03:00-04:00",
        source="mara_testimony",
        confidence=0.7,
        kind=ClueKind.RUMOR,
    ))
    
    return graph


class TestTripleBasics:
    """Tests for Triple dataclass functionality."""

    def test_triple_creation(self) -> None:
        """Triple should be created with all fields."""
        triple = Triple(
            subject="Test",
            predicate="has",
            object="value",
            source="test_source",
        )
        
        assert triple.subject == "Test"
        assert triple.predicate == "has"
        assert triple.object == "value"
        assert triple.source == "test_source"
        assert triple.confidence == 1.0
        assert triple.kind == ClueKind.FACT
        assert triple.disputed is False

    def test_confidence_clamping(self) -> None:
        """Confidence should be clamped to [0, 1]."""
        high = Triple("A", "b", "c", "src", confidence=1.5)
        low = Triple("A", "b", "c", "src", confidence=-0.5)
        
        assert high.confidence == 1.0
        assert low.confidence == 0.0

    def test_triple_equality(self) -> None:
        """Triples with same subject/predicate/object should be equal."""
        t1 = Triple("A", "b", "c", "src1", confidence=0.9)
        t2 = Triple("A", "b", "c", "src2", confidence=0.5)
        
        assert t1 == t2

    def test_triple_inequality(self) -> None:
        """Triples with different values should not be equal."""
        t1 = Triple("A", "b", "c", "src")
        t2 = Triple("A", "b", "d", "src")
        
        assert t1 != t2

    def test_triple_matches_subject(self) -> None:
        """Triple should match on subject."""
        triple = Triple("Test", "has", "value", "src")
        
        assert triple.matches("Test", None) is True
        assert triple.matches("Other", None) is False

    def test_triple_matches_predicate(self) -> None:
        """Triple should match on predicate."""
        triple = Triple("Test", "has", "value", "src")
        
        assert triple.matches(None, "has") is True
        assert triple.matches(None, "other") is False

    def test_triple_matches_both(self) -> None:
        """Triple should match on both subject and predicate."""
        triple = Triple("Test", "has", "value", "src")
        
        assert triple.matches("Test", "has") is True
        assert triple.matches("Test", "other") is False


class TestClueGraphOperations:
    """Tests for ClueGraph CRUD operations."""

    def test_add_triple(self, empty_graph: ClueGraph) -> None:
        """Adding a triple should increase graph size."""
        triple = Triple("A", "b", "c", "src")
        result = empty_graph.add_triple(triple)
        
        assert result is True
        assert len(empty_graph) == 1

    def test_add_duplicate_triple(self, empty_graph: ClueGraph) -> None:
        """Adding a duplicate triple should return False."""
        triple = Triple("A", "b", "c", "src")
        empty_graph.add_triple(triple)
        result = empty_graph.add_triple(triple)
        
        assert result is False
        assert len(empty_graph) == 1

    def test_get_by_subject(self, populated_graph: ClueGraph) -> None:
        """Should retrieve triples by subject."""
        results = populated_graph.get_by_subject("DockLog")
        
        assert len(results) == 1
        assert results[0].predicate == "timestamp"

    def test_get_by_predicate(self, populated_graph: ClueGraph) -> None:
        """Should retrieve triples by predicate."""
        results = populated_graph.get_by_predicate("timestamp")
        
        assert len(results) == 1
        assert results[0].subject == "DockLog"

    def test_get_by_subject_predicate(self, populated_graph: ClueGraph) -> None:
        """Should retrieve triples by both subject and predicate."""
        results = populated_graph.get_by_subject_predicate("DockLog", "timestamp")
        
        assert len(results) == 1
        assert results[0].object == "03:17"

    def test_get_facts(self, populated_graph: ClueGraph) -> None:
        """Should retrieve only FACT triples."""
        facts = populated_graph.get_facts()
        
        assert len(facts) == 2
        assert all(f.kind == ClueKind.FACT for f in facts)

    def test_get_rumors(self, populated_graph: ClueGraph) -> None:
        """Should retrieve only RUMOR triples."""
        rumors = populated_graph.get_rumors()
        
        assert len(rumors) == 1
        assert rumors[0].subject == "Mara"

    def test_get_by_source(self, populated_graph: ClueGraph) -> None:
        """Should retrieve triples by source clue."""
        results = populated_graph.get_by_source("dock_log")
        
        assert len(results) == 1
        assert results[0].subject == "DockLog"


class TestDisputedTriples:
    """Tests for disputed triple handling."""

    def test_mark_disputed(self, populated_graph: ClueGraph) -> None:
        """Should mark matching triples as disputed."""
        count = populated_graph.mark_disputed("DockLog", "timestamp")
        
        assert count == 1
        disputed = populated_graph.get_disputed()
        assert len(disputed) == 1

    def test_downgrade_to_rumor(self, populated_graph: ClueGraph) -> None:
        """Should downgrade a FACT to RUMOR."""
        triple = populated_graph.get_by_subject("DockLog")[0]
        assert triple.kind == ClueKind.FACT
        
        populated_graph.downgrade_to_rumor(triple)
        
        updated = populated_graph.get_by_subject("DockLog")[0]
        assert updated.kind == ClueKind.RUMOR


class TestSerialization:
    """Tests for graph serialization."""

    def test_to_dict(self, populated_graph: ClueGraph) -> None:
        """Should serialize graph to dictionary."""
        data = populated_graph.to_dict()
        
        assert "triples" in data
        assert len(data["triples"]) == 3

    def test_from_dict(self, populated_graph: ClueGraph) -> None:
        """Should deserialize graph from dictionary."""
        data = populated_graph.to_dict()
        restored = ClueGraph.from_dict(data)
        
        assert len(restored) == len(populated_graph)

    def test_roundtrip(self, populated_graph: ClueGraph) -> None:
        """Serialization roundtrip should preserve data."""
        data = populated_graph.to_dict()
        restored = ClueGraph.from_dict(data)
        
        original_subjects = {t.subject for t in populated_graph.triples}
        restored_subjects = {t.subject for t in restored.triples}
        
        assert original_subjects == restored_subjects


class TestNarratorSummary:
    """Tests for narrator-facing summaries."""

    def test_summary_includes_facts(self, populated_graph: ClueGraph) -> None:
        """Summary should include high-confidence facts."""
        summary = populated_graph.get_summary_for_narrator()
        
        assert any("DockLog" in s for s in summary)

    def test_summary_marks_rumors(self, populated_graph: ClueGraph) -> None:
        """Summary should mark rumors."""
        summary = populated_graph.get_summary_for_narrator()
        
        rumor_statements = [s for s in summary if "[RUMOR]" in s]
        assert len(rumor_statements) == 1
