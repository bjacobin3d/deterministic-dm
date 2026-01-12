# Stateful Mystery DM (Portfolio Project Spec)
*A constrained, tool-driven LLM “Dungeon Master” running inside a deterministic simulation engine — not a chatbot, not RAG.*

---

## 0) Elevator Pitch (for README + portfolio)
**Stateful Mystery DM** is a small, playable narrative game where the LLM acts as a *constrained writer* inside a *deterministic rules engine*. The engine owns truth (world state, clue graph, timeline, rules). The LLM proposes structured plans and then narrates only validated outcomes. The app includes a **glass-box inspector UI** that shows state diffs, rule decisions, tool calls, and clue consistency checks — demonstrating production-style reliability and debuggability for AI systems.

---

## 1) Goals
### Must-haves (portfolio signals)
- **LLM as tool-using component** (planner → engine → narrator loop)
- **Deterministic rules engine** owns truth; model can’t “make stuff real”
- **Clue Graph** (lightweight knowledge graph) with **contradiction detection**
- **Pacing controller** to prevent premature reveals
- **Inspector UI** with:
  - world state diff per turn
  - tool call inputs/outputs
  - rule resolution log (why actions were accepted/rejected)
  - clue board + timeline view

### Non-goals (keep scope small)
- No open-world sandbox
- No long content pipeline, no procedural map generation
- No RAG/embeddings required (this is state + logic)

---

## 2) Tech Stack (marketable, current AI/ML-friendly)
### Frontend
- **Nuxt 3 (Vue 3) + TypeScript**  
  Marketable web stack + SSR option; Vue-friendly but still modern.
- UI library: **TailwindCSS** (or Nuxt UI)
- E2E tests: **Playwright**

### Backend
- **Python 3.12 + FastAPI**  
  Marketable for AI/ML systems, strong ecosystem, easy tool-call orchestration.
- Schema/validation: **Pydantic v2** (JSON schema generation for tool contracts)
- Deterministic engine: pure Python module (unit-testable)

### Storage
- Dev: **SQLite** (fast iteration)
- Production option: **PostgreSQL** (via SQLModel/SQLAlchemy)
- Optional (nice): event log table for replay + debugging

### LLM Provider (abstracted)
- Use an **OpenAI-compatible client interface** with adapters for:
  - OpenAI / Anthropic / Groq (whatever you demo with)
- Must support **structured outputs** (JSON schema) / tool calling.

### Observability (small but impressive)
- **OpenTelemetry** tracing (optional)
- Structured logging (JSON logs) for tool calls + engine events

### Deployment
- Dockerized
- Deploy to **Fly.io / Render / Railway** (pick one)

**Why this stack is marketable:** TypeScript + Vue/Nuxt on the front; Python/FastAPI + Pydantic tool schemas on the back; deterministic AI systems with evaluatable behavior; production-friendly instrumentation.

---

## 3) Key Differentiators (NOT “just a chatbot”)
### A) Two-phase LLM design
1. **Planner Call**: LLM outputs *structured JSON* describing intent + candidate actions.
2. **Engine Resolution**: deterministic rules validate & apply state changes.
3. **Narrator Call**: LLM writes prose *only from validated facts and results*.

### B) Clue Graph as truth system (no embeddings)
- Each discovered clue adds facts as triples (subject, predicate, object).
- Contradiction rules prevent inconsistent world facts from being added silently.
- Conflicts become:
  - rejected patches OR
  - “rumor” facts with confidence + source attribution

### C) Pacing controller
- A simple tension/reveal meter gates what clue tiers can appear when.
- Prevents answer dumping and keeps mystery structure intact.

---

## 4) Minimal Scope (portfolio-sized)
### Mini-campaign size
- **3 locations**
- **4 NPCs**
- **10 clues**
- **1 core mystery**
- Playtime: **30–60 minutes**

### UI
- Two-pane layout:
  - **Left**: story transcript (player + narrator)
  - **Right**: Inspector tabs:
    - State (pretty JSON + diff)
    - Clues (graph list)
    - Timeline (events)
    - Logs (tool calls + engine decisions)

---

## 5) System Architecture
### Backend modules
- `llm/`
  - `client.py` (provider-agnostic)
  - `prompts.py` (planner + narrator templates)
- `engine/`
  - `world_state.py`
  - `rules.py`
  - `resolver.py` (main “resolve intent” entry)
  - `pacing.py`
- `clues/`
  - `graph.py` (triples + contradiction checks)
- `api/`
  - `routes_game.py` (turn endpoint)
  - `schemas.py` (Pydantic models)
- `db/`
  - `models.py` (Run, Turn, EventLog, Snapshot)

### Frontend pages
- `/` start run + choose campaign
- `/run/:id` main play UI with inspector
- `/replay/:id` replay turns from logs (optional nice-to-have)

---

## 6) Core Turn Loop (the “engine owns truth” flow)
1. Player enters text input (e.g., “I try to pick the hatch lock.”)
2. Backend calls **Planner LLM** with:
   - player message
   - short allowed action schema
   - current state summary (NOT full raw state)
3. Planner returns `PlanIntent` JSON (structured)
4. Backend passes `PlanIntent` to `RulesEngine.resolve()`:
   - validates action legality
   - computes checks (seeded RNG)
   - generates `StatePatch` + `Events`
   - updates pacing meter
5. `ClueGraph.apply(patch)` validates new facts (reject or mark rumor)
6. Backend calls **Narrator LLM** with:
   - validated outcome + events
   - allowed facts list
   - style/voice constraints
7. Save turn log + state snapshot
8. Return narration + inspector payload to UI

---

## 7) Deterministic Rules Engine (minimal but real)
### Example mechanics (keep small)
- Actions: `MOVE`, `SEARCH`, `TALK`, `USE_ITEM`, `EXAMINE`, `WAIT`
- Checks: `TECH`, `OBSERVE`, `CHARM` (0–5)
- Gating:
  - locked areas require key/item
  - NPC cooperation depends on flags + recent choices
- Seeded RNG:
  - deterministic per run + turn to allow replay reproducibility

### “Reject hallucinations” rule
If planner suggests impossible actions (teleport, conjure items):
- Engine rejects with a reason code
- Narrator writes a grounded failure description
- Inspector shows rejection reason

---

## 8) Data Model (backend)
### WorldState (stored per run)
- `location_id`
- `inventory: [ItemId]`
- `npc_states: { npc_id: { trust, flags... } }`
- `flags: { ... }` (booleans for milestones)
- `stats: { TECH, OBSERVE, CHARM }`
- `pacing: { tension: 0..100, tier: 1..3 }`

### Event log (stored per turn)
- planner request + response
- engine decision
- state patch
- narrator request + response
- contradictions if any

---

## 9) Clue Graph (triples + contradiction detection)
### Triple format
- `subject: str`
- `predicate: str`
- `object: str | number | date`
- `source: clue_id`
- `confidence: 0..1`
- `kind: FACT | RUMOR`

### Examples
- `(DockLog, timestamp, "03:17")`
- `(Idol, has_symbol, "octagon")`
- `(Mara, alibi, "with Len 03:00-04:00")`

### Contradiction rules (simple, impressive)
- Unique predicates (only one true):
  - `timestamp`, `location_at_time`, `cause_of_signal`
- If conflict:
  - either **reject patch**
  - or accept as `RUMOR` with lower confidence + explicit “disputed” marker

---

## 10) Pacing Controller
A lightweight meter:
- `tension` increases on discoveries, danger, conflict
- `tier` derived from tension:
  - Tier 1: surface clues
  - Tier 2: contradictions + red herrings
  - Tier 3: key reveals / solution-enabling facts

**Rule:** certain clues have `min_tier` requirement.

---

## 11) Campaign: “Isle of Echoes” (compact Lost-ish vibe)
### Locations (3)
1. **Beach Wreck**
2. **Inland Hatch**
3. **Radio Tower**

### NPCs (4)
- **Mara (medic)**: protective, hides fear
- **Len (engineer)**: rational, suspicious of “supernatural”
- **Kite (silent kid)**: knows paths, communicates indirectly
- **The Voice** (radio): might be real, might be a loop

### Core mystery
The radio tower broadcasts recordings that appear to be **from the future**. The player must determine whether:
- time loop is real,
- someone is staging it,
- or the island is replaying stored transmissions.

### Clues (10) — define each with:
- description
- unlock conditions (location, item, pacing tier)
- triples added to clue graph

Example clue list (outline)
1. **Dock Log** (Beach): timestamp anomaly
2. **Octagon Idol** (Beach): recurring symbol
3. **Burned Map Fragment** (Beach): hatch coordinates partial
4. **Hatch Door Scratch Marks** (Hatch): forced entry evidence
5. **Battery Cache** (Hatch): suggests prior occupants
6. **Handwritten Transcript** (Hatch): mentions “your next question”
7. **Radio Frequency Note** (Tower): nonstandard band
8. **Spool Tape** (Tower): recorded “future” voice line
9. **Kite’s Drawing** (any): shows tower + octagon + storm
10. **Engineer’s Calibration** (Tower): proves transmission looping pattern

---

## 12) Tool Contracts (Pydantic → JSON Schema)
### `PlanIntent` (Planner output)
Fields:
- `player_intent: str`
- `action_type: "MOVE"|"SEARCH"|"TALK"|"USE_ITEM"|"EXAMINE"|"WAIT"`
- `target: str | None` (npc_id, item_id, location_id, object)
- `approach: str` (how the player does it)
- `questions_to_engine: list[str]` (optional)
- `risk_level: "LOW"|"MED"|"HIGH"`
- `candidate_actions: list[{action_type, target, approach, confidence}]` (optional)

### `ResolveOutcome` (Engine output)
Fields:
- `accepted: bool`
- `reason_code: str` (e.g., `IMPOSSIBLE_ACTION`, `MISSING_ITEM`, `FAILED_CHECK`)
- `events: list[Event]`
- `state_patch: dict` (JSON patch-like)
- `new_clues: list[clue_id]`
- `tension_delta: int`

### `NarrationRequest` (Narrator input)
Fields:
- `outcome_summary: str`
- `events: list[Event]`
- `allowed_facts: list[str]` (bullet facts the narrator may mention)
- `style: { tone, verbosity, tense }`

---

## 13) Inspector UI Payload (what to show every turn)
- Planner JSON (collapsed)
- Engine decision + reason code
- State diff (before/after)
- New clues + triples
- Contradictions (if any)
- Narrator output text

This “glass box” is the portfolio flex.

---

## 14) Testing (small but impressive)
### Unit tests (pytest)
- Rules engine:
  - impossible actions rejected
  - item gates enforce constraints
  - seeded RNG yields stable results
- Clue graph:
  - contradiction detection works
  - rumor labeling works
- Pacing:
  - tier gating blocks early reveals

### Golden-path scenario tests
- “The mystery remains solvable” check:
  - run through a scripted set of turns
  - ensure key clue is discoverable by tier 3

### E2E tests (Playwright)
- start run
- take an action
- confirm inspector shows logs and state changes

---

## 15) Milestones (keep it tight)
1. **Day 1–2:** Engine skeleton + state + patching + seeded RNG
2. **Day 3:** Planner JSON schema + tool-call integration
3. **Day 4:** Narrator grounded response + inspector logs
4. **Day 5:** Clue graph + contradictions
5. **Day 6:** Pacing controller + clue gating
6. **Day 7:** Campaign content + polish + deploy

---

## 16) Demo Script (60–90 seconds)
1. Start run, show inspector
2. Player: “I teleport into the hatch.”
3. Planner suggests action
4. Engine rejects: `IMPOSSIBLE_ACTION`
5. Narrator describes grounded failure
6. Inspector shows:
   - rejected action + reason
   - state unchanged
7. Player: “I search the wreck for anything with symbols.”
8. Engine accepts; new clue adds octagon triple
9. Inspector shows clue graph update + tension increase

---

## 17) Repo Structure (suggested)
- `/apps/web` (Nuxt 3)
- `/apps/api` (FastAPI)
- `/packages/engine` (pure python engine module)
- `/packages/clues` (clue graph + validation)
- `/infra` (docker-compose, deploy configs)

---

## 18) README bullets (copy/paste)
- Deterministic simulation engine owns truth; LLM cannot invent world facts.
- Two-phase generation: **Planner JSON → Engine Resolve → Grounded Narration**.
- Clue Graph with contradiction detection (facts vs rumors).
- Inspector UI provides state diffs, tool traces, and rule decisions for debugging.
- Seeded RNG enables reproducible runs and replay.

---

## 19) Optional Enhancements (choose 1–2 max)
- Rewind/branching: snapshot per turn, “fork run” button
- Replay mode: rebuild transcript from event logs deterministically
- Export run: produce a “case file” PDF of clues + timeline + ending

---

## 20) What NOT to do (scope traps)
- Don’t add embeddings/RAG “because it’s AI”
- Don’t create more than 3 locations or more than 10 clues
- Don’t generate arbitrary new NPCs/items on the fly
- Don’t let the narrator see raw state (always provide allowed facts)

---

## 21) What makes this portfolio-worthy (the headline)
**This is a production-style AI system**: constrained generation, deterministic validation, debuggable tool traces, reproducible runs, and explicit consistency guarantees — a strong signal that you can ship AI features safely and reliably, not just write prompts.
