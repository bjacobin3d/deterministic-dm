"""
Clue graph implementation using a triple store.

Manages discovered facts as subject-predicate-object triples with
source attribution and confidence tracking.
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class ClueKind(str, Enum):
    """Classification of knowledge certainty."""

    FACT = "FACT"
    RUMOR = "RUMOR"


@dataclass
class Triple:
    """
    A single fact represented as a subject-predicate-object triple.
    
    Attributes:
        subject: The entity being described.
        predicate: The relationship or property.
        object: The value or related entity.
        source: ID of the clue that provided this fact.
        confidence: Certainty level from 0.0 to 1.0.
        kind: Whether this is verified fact or unconfirmed rumor.
        disputed: Whether this triple conflicts with another.
    """

    subject: str
    predicate: str
    object: str | int | float
    source: str
    confidence: float = 1.0
    kind: ClueKind = ClueKind.FACT
    disputed: bool = False

    def __post_init__(self) -> None:
        self.confidence = max(0.0, min(1.0, self.confidence))

    def matches(self, subject: str | None, predicate: str | None) -> bool:
        """Check if triple matches given subject and/or predicate."""
        if subject is not None and self.subject != subject:
            return False
        if predicate is not None and self.predicate != predicate:
            return False
        return True

    def to_dict(self) -> dict[str, Any]:
        """Serialize to dictionary."""
        return {
            "subject": self.subject,
            "predicate": self.predicate,
            "object": self.object,
            "source": self.source,
            "confidence": self.confidence,
            "kind": self.kind.value,
            "disputed": self.disputed,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Triple":
        """Deserialize from dictionary."""
        return cls(
            subject=data["subject"],
            predicate=data["predicate"],
            object=data["object"],
            source=data["source"],
            confidence=data.get("confidence", 1.0),
            kind=ClueKind(data.get("kind", "FACT")),
            disputed=data.get("disputed", False),
        )

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Triple):
            return NotImplemented
        return (
            self.subject == other.subject
            and self.predicate == other.predicate
            and self.object == other.object
        )

    def __hash__(self) -> int:
        return hash((self.subject, self.predicate, self.object))


@dataclass
class ClueGraph:
    """
    A knowledge graph storing discovered facts as triples.
    
    Provides methods for adding, querying, and managing facts
    with support for contradiction detection through the validation layer.
    """

    triples: list[Triple] = field(default_factory=list)
    _index_by_subject: dict[str, list[int]] = field(default_factory=dict)
    _index_by_predicate: dict[str, list[int]] = field(default_factory=dict)

    def _rebuild_indices(self) -> None:
        """Rebuild internal indices after bulk operations."""
        self._index_by_subject.clear()
        self._index_by_predicate.clear()
        
        for idx, triple in enumerate(self.triples):
            self._index_by_subject.setdefault(triple.subject, []).append(idx)
            self._index_by_predicate.setdefault(triple.predicate, []).append(idx)

    def add_triple(self, triple: Triple) -> bool:
        """
        Add a triple to the graph.
        
        Note: This method does not perform contradiction checking.
        Use ContradictionChecker.validate_and_add() for safe additions.
        
        Args:
            triple: The triple to add.
            
        Returns:
            True if added, False if exact duplicate exists.
        """
        if triple in self.triples:
            return False
            
        idx = len(self.triples)
        self.triples.append(triple)
        self._index_by_subject.setdefault(triple.subject, []).append(idx)
        self._index_by_predicate.setdefault(triple.predicate, []).append(idx)
        return True

    def get_by_subject(self, subject: str) -> list[Triple]:
        """Get all triples with the given subject."""
        indices = self._index_by_subject.get(subject, [])
        return [self.triples[i] for i in indices]

    def get_by_predicate(self, predicate: str) -> list[Triple]:
        """Get all triples with the given predicate."""
        indices = self._index_by_predicate.get(predicate, [])
        return [self.triples[i] for i in indices]

    def get_by_subject_predicate(self, subject: str, predicate: str) -> list[Triple]:
        """Get all triples matching both subject and predicate."""
        return [t for t in self.get_by_subject(subject) if t.predicate == predicate]

    def get_facts(self) -> list[Triple]:
        """Get all triples marked as FACT."""
        return [t for t in self.triples if t.kind == ClueKind.FACT]

    def get_rumors(self) -> list[Triple]:
        """Get all triples marked as RUMOR."""
        return [t for t in self.triples if t.kind == ClueKind.RUMOR]

    def get_disputed(self) -> list[Triple]:
        """Get all triples marked as disputed."""
        return [t for t in self.triples if t.disputed]

    def get_by_source(self, source: str) -> list[Triple]:
        """Get all triples from a specific clue source."""
        return [t for t in self.triples if t.source == source]

    def mark_disputed(self, subject: str, predicate: str) -> int:
        """
        Mark all triples matching subject/predicate as disputed.
        
        Returns:
            Number of triples marked.
        """
        count = 0
        for triple in self.get_by_subject_predicate(subject, predicate):
            if not triple.disputed:
                triple.disputed = True
                count += 1
        return count

    def downgrade_to_rumor(self, triple: Triple) -> None:
        """Downgrade a triple from FACT to RUMOR."""
        if triple in self.triples:
            idx = self.triples.index(triple)
            self.triples[idx].kind = ClueKind.RUMOR

    def to_dict(self) -> dict[str, Any]:
        """Serialize the entire graph."""
        return {
            "triples": [t.to_dict() for t in self.triples],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ClueGraph":
        """Deserialize from dictionary."""
        graph = cls()
        for triple_data in data.get("triples", []):
            graph.add_triple(Triple.from_dict(triple_data))
        return graph

    def get_summary_for_narrator(self) -> list[str]:
        """
        Generate a list of fact statements for the narrator.
        
        Only includes high-confidence facts, formatted as natural language.
        """
        statements = []
        for triple in self.triples:
            if triple.kind == ClueKind.FACT and triple.confidence >= 0.7:
                statements.append(
                    f"{triple.subject} {triple.predicate} {triple.object}"
                )
            elif triple.kind == ClueKind.RUMOR:
                statements.append(
                    f"[RUMOR] {triple.subject} {triple.predicate} {triple.object}"
                )
        return statements

    def __len__(self) -> int:
        return len(self.triples)

    def __bool__(self) -> bool:
        return len(self.triples) > 0
