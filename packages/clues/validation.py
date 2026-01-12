"""
Contradiction detection and validation for clue graph operations.

Ensures data consistency by detecting conflicts between facts and
handling them according to defined rules.
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Any

from .graph import ClueGraph, ClueKind, Triple


class ConflictResolution(str, Enum):
    """How a contradiction was resolved."""

    REJECTED = "REJECTED"
    DOWNGRADED_NEW = "DOWNGRADED_NEW"
    DOWNGRADED_EXISTING = "DOWNGRADED_EXISTING"
    BOTH_DISPUTED = "BOTH_DISPUTED"
    NO_CONFLICT = "NO_CONFLICT"


@dataclass
class ValidationResult:
    """Result of attempting to add a triple to the graph."""

    success: bool
    resolution: ConflictResolution
    added_triple: Triple | None = None
    conflicting_triples: list[Triple] = field(default_factory=list)
    message: str = ""

    def to_dict(self) -> dict[str, Any]:
        """Serialize to dictionary."""
        return {
            "success": self.success,
            "resolution": self.resolution.value,
            "added_triple": self.added_triple.to_dict() if self.added_triple else None,
            "conflicting_triples": [t.to_dict() for t in self.conflicting_triples],
            "message": self.message,
        }


class ContradictionChecker:
    """
    Validates triples before insertion and handles contradictions.
    
    Certain predicates are considered "unique" - only one true value
    can exist for a given subject. When conflicts arise, the checker
    either rejects the new triple or downgrades it to a rumor based
    on confidence scores.
    """

    UNIQUE_PREDICATES: set[str] = {
        "timestamp",
        "location_at_time",
        "cause_of_signal",
        "identity",
        "death_time",
        "murder_weapon",
    }

    def __init__(self, graph: ClueGraph) -> None:
        """
        Initialize checker with a clue graph.
        
        Args:
            graph: The clue graph to validate against.
        """
        self.graph = graph

    def is_unique_predicate(self, predicate: str) -> bool:
        """Check if a predicate allows only one value per subject."""
        return predicate in self.UNIQUE_PREDICATES

    def find_conflicts(self, triple: Triple) -> list[Triple]:
        """
        Find existing triples that conflict with the given triple.
        
        Only checks unique predicates and looks for different values
        for the same subject-predicate pair.
        """
        if not self.is_unique_predicate(triple.predicate):
            return []
            
        existing = self.graph.get_by_subject_predicate(triple.subject, triple.predicate)
        conflicts = [t for t in existing if t.object != triple.object]
        return conflicts

    def validate_and_add(
        self,
        triple: Triple,
        force_rumor: bool = False,
    ) -> ValidationResult:
        """
        Validate a triple and add it to the graph if valid.
        
        For unique predicates with conflicts:
        - If new triple has higher confidence: downgrade existing to rumor
        - If existing has higher confidence: add new as rumor
        - If equal confidence: mark both as disputed
        
        Args:
            triple: The triple to add.
            force_rumor: If True, add as rumor regardless of conflicts.
            
        Returns:
            ValidationResult describing the outcome.
        """
        if force_rumor:
            triple.kind = ClueKind.RUMOR
            self.graph.add_triple(triple)
            return ValidationResult(
                success=True,
                resolution=ConflictResolution.NO_CONFLICT,
                added_triple=triple,
                message="Added as rumor (forced)",
            )

        conflicts = self.find_conflicts(triple)
        
        if not conflicts:
            self.graph.add_triple(triple)
            return ValidationResult(
                success=True,
                resolution=ConflictResolution.NO_CONFLICT,
                added_triple=triple,
                message="Added without conflicts",
            )

        highest_existing_confidence = max(c.confidence for c in conflicts)
        
        if triple.confidence > highest_existing_confidence:
            for conflict in conflicts:
                self.graph.downgrade_to_rumor(conflict)
                conflict.disputed = True
            
            triple.disputed = True
            self.graph.add_triple(triple)
            
            return ValidationResult(
                success=True,
                resolution=ConflictResolution.DOWNGRADED_EXISTING,
                added_triple=triple,
                conflicting_triples=conflicts,
                message=f"New fact accepted; {len(conflicts)} existing fact(s) downgraded to rumor",
            )
        
        elif triple.confidence < highest_existing_confidence:
            triple.kind = ClueKind.RUMOR
            triple.disputed = True
            self.graph.add_triple(triple)
            
            return ValidationResult(
                success=True,
                resolution=ConflictResolution.DOWNGRADED_NEW,
                added_triple=triple,
                conflicting_triples=conflicts,
                message="Added as rumor due to conflicting higher-confidence fact",
            )
        
        else:
            for conflict in conflicts:
                conflict.disputed = True
            
            triple.disputed = True
            self.graph.add_triple(triple)
            
            return ValidationResult(
                success=True,
                resolution=ConflictResolution.BOTH_DISPUTED,
                added_triple=triple,
                conflicting_triples=conflicts,
                message="Equal confidence conflict; all versions marked as disputed",
            )

    def validate_batch(
        self,
        triples: list[Triple],
    ) -> list[ValidationResult]:
        """
        Validate and add multiple triples.
        
        Args:
            triples: List of triples to add.
            
        Returns:
            List of validation results, one per triple.
        """
        return [self.validate_and_add(t) for t in triples]

    def get_contradiction_summary(self) -> dict[str, list[dict[str, Any]]]:
        """
        Get a summary of all contradictions in the graph.
        
        Groups disputed triples by subject-predicate pairs.
        """
        disputed = self.graph.get_disputed()
        grouped: dict[str, list[dict[str, Any]]] = {}
        
        for triple in disputed:
            key = f"{triple.subject}:{triple.predicate}"
            if key not in grouped:
                grouped[key] = []
            grouped[key].append({
                "object": triple.object,
                "source": triple.source,
                "confidence": triple.confidence,
                "kind": triple.kind.value,
            })
        
        return grouped
