"""
Unit tests for contradiction detection.

Verifies conflict detection and resolution logic.
"""

import pytest
from packages.clues.graph import ClueGraph, Triple, ClueKind
from packages.clues.validation import ContradictionChecker, ConflictResolution


@pytest.fixture
def empty_graph() -> ClueGraph:
    """Create an empty clue graph."""
    return ClueGraph()


@pytest.fixture
def checker(empty_graph: ClueGraph) -> ContradictionChecker:
    """Create a contradiction checker with empty graph."""
    return ContradictionChecker(empty_graph)


class TestUniquePredicates:
    """Tests for unique predicate identification."""

    def test_timestamp_is_unique(self, checker: ContradictionChecker) -> None:
        """timestamp should be a unique predicate."""
        assert checker.is_unique_predicate("timestamp") is True

    def test_location_at_time_is_unique(self, checker: ContradictionChecker) -> None:
        """location_at_time should be a unique predicate."""
        assert checker.is_unique_predicate("location_at_time") is True

    def test_arbitrary_predicate_not_unique(self, checker: ContradictionChecker) -> None:
        """Arbitrary predicates should not be unique."""
        assert checker.is_unique_predicate("has_color") is False


class TestConflictDetection:
    """Tests for finding conflicts between triples."""

    def test_no_conflict_different_subject(self, checker: ContradictionChecker) -> None:
        """Different subjects should not conflict."""
        checker.graph.add_triple(Triple(
            subject="A",
            predicate="timestamp",
            object="03:17",
            source="src1",
        ))
        
        new_triple = Triple(
            subject="B",
            predicate="timestamp",
            object="04:30",
            source="src2",
        )
        
        conflicts = checker.find_conflicts(new_triple)
        assert len(conflicts) == 0

    def test_no_conflict_same_value(self, checker: ContradictionChecker) -> None:
        """Same value should not conflict."""
        checker.graph.add_triple(Triple(
            subject="A",
            predicate="timestamp",
            object="03:17",
            source="src1",
        ))
        
        new_triple = Triple(
            subject="A",
            predicate="timestamp",
            object="03:17",
            source="src2",
        )
        
        conflicts = checker.find_conflicts(new_triple)
        assert len(conflicts) == 0

    def test_conflict_different_value(self, checker: ContradictionChecker) -> None:
        """Different value for unique predicate should conflict."""
        checker.graph.add_triple(Triple(
            subject="A",
            predicate="timestamp",
            object="03:17",
            source="src1",
        ))
        
        new_triple = Triple(
            subject="A",
            predicate="timestamp",
            object="04:30",
            source="src2",
        )
        
        conflicts = checker.find_conflicts(new_triple)
        assert len(conflicts) == 1

    def test_no_conflict_non_unique_predicate(self, checker: ContradictionChecker) -> None:
        """Non-unique predicates should not conflict."""
        checker.graph.add_triple(Triple(
            subject="A",
            predicate="has_color",
            object="red",
            source="src1",
        ))
        
        new_triple = Triple(
            subject="A",
            predicate="has_color",
            object="blue",
            source="src2",
        )
        
        conflicts = checker.find_conflicts(new_triple)
        assert len(conflicts) == 0


class TestConflictResolution:
    """Tests for conflict resolution strategies."""

    def test_no_conflict_adds_normally(self, checker: ContradictionChecker) -> None:
        """Non-conflicting triples should be added as facts."""
        triple = Triple(
            subject="A",
            predicate="timestamp",
            object="03:17",
            source="src",
        )
        
        result = checker.validate_and_add(triple)
        
        assert result.success is True
        assert result.resolution == ConflictResolution.NO_CONFLICT
        assert len(checker.graph) == 1

    def test_higher_confidence_downgrades_existing(self, checker: ContradictionChecker) -> None:
        """Higher confidence new triple should downgrade existing."""
        checker.graph.add_triple(Triple(
            subject="A",
            predicate="timestamp",
            object="03:17",
            source="src1",
            confidence=0.7,
        ))
        
        new_triple = Triple(
            subject="A",
            predicate="timestamp",
            object="04:30",
            source="src2",
            confidence=0.9,
        )
        
        result = checker.validate_and_add(new_triple)
        
        assert result.success is True
        assert result.resolution == ConflictResolution.DOWNGRADED_EXISTING
        
        existing = checker.graph.get_by_subject_predicate("A", "timestamp")
        rumors = [t for t in existing if t.kind == ClueKind.RUMOR]
        facts = [t for t in existing if t.kind == ClueKind.FACT]
        
        assert len(rumors) == 1
        assert len(facts) == 1
        assert facts[0].object == "04:30"

    def test_lower_confidence_becomes_rumor(self, checker: ContradictionChecker) -> None:
        """Lower confidence new triple should be added as rumor."""
        checker.graph.add_triple(Triple(
            subject="A",
            predicate="timestamp",
            object="03:17",
            source="src1",
            confidence=0.9,
        ))
        
        new_triple = Triple(
            subject="A",
            predicate="timestamp",
            object="04:30",
            source="src2",
            confidence=0.5,
        )
        
        result = checker.validate_and_add(new_triple)
        
        assert result.success is True
        assert result.resolution == ConflictResolution.DOWNGRADED_NEW
        assert result.added_triple is not None
        assert result.added_triple.kind == ClueKind.RUMOR

    def test_equal_confidence_marks_disputed(self, checker: ContradictionChecker) -> None:
        """Equal confidence should mark both as disputed."""
        checker.graph.add_triple(Triple(
            subject="A",
            predicate="timestamp",
            object="03:17",
            source="src1",
            confidence=0.8,
        ))
        
        new_triple = Triple(
            subject="A",
            predicate="timestamp",
            object="04:30",
            source="src2",
            confidence=0.8,
        )
        
        result = checker.validate_and_add(new_triple)
        
        assert result.success is True
        assert result.resolution == ConflictResolution.BOTH_DISPUTED
        
        disputed = checker.graph.get_disputed()
        assert len(disputed) == 2

    def test_force_rumor_bypasses_conflict_check(self, checker: ContradictionChecker) -> None:
        """Force rumor flag should bypass conflict checking."""
        triple = Triple(
            subject="A",
            predicate="timestamp",
            object="03:17",
            source="src",
            confidence=1.0,
        )
        
        result = checker.validate_and_add(triple, force_rumor=True)
        
        assert result.success is True
        assert result.added_triple is not None
        assert result.added_triple.kind == ClueKind.RUMOR


class TestBatchValidation:
    """Tests for batch validation of multiple triples."""

    def test_validate_batch(self, checker: ContradictionChecker) -> None:
        """Should validate multiple triples in order."""
        triples = [
            Triple("A", "timestamp", "03:17", "src1", confidence=0.9),
            Triple("A", "timestamp", "04:30", "src2", confidence=0.5),
            Triple("B", "timestamp", "05:00", "src3", confidence=1.0),
        ]
        
        results = checker.validate_batch(triples)
        
        assert len(results) == 3
        assert results[0].resolution == ConflictResolution.NO_CONFLICT
        assert results[1].resolution == ConflictResolution.DOWNGRADED_NEW
        assert results[2].resolution == ConflictResolution.NO_CONFLICT


class TestContradictionSummary:
    """Tests for contradiction summary generation."""

    def test_summary_groups_by_subject_predicate(self, checker: ContradictionChecker) -> None:
        """Summary should group disputes by subject-predicate."""
        t1 = Triple("A", "timestamp", "03:17", "src1", confidence=0.8)
        t2 = Triple("A", "timestamp", "04:30", "src2", confidence=0.8)
        
        checker.validate_and_add(t1)
        checker.validate_and_add(t2)
        
        summary = checker.get_contradiction_summary()
        
        assert "A:timestamp" in summary
        assert len(summary["A:timestamp"]) == 2

    def test_summary_empty_for_no_disputes(self, checker: ContradictionChecker) -> None:
        """Summary should be empty when no disputes exist."""
        t1 = Triple("A", "timestamp", "03:17", "src1")
        t2 = Triple("B", "timestamp", "04:30", "src2")
        
        checker.validate_and_add(t1)
        checker.validate_and_add(t2)
        
        summary = checker.get_contradiction_summary()
        
        assert len(summary) == 0
