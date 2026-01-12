export interface NPCState {
  npc_id: string;
  trust: number;
  location_id: string | null;
  flags: Record<string, boolean>;
  met: boolean;
}

export interface PacingState {
  tension: number;
  tier: number;
}

export interface WorldState {
  location_id: string;
  inventory: string[];
  npc_states: Record<string, NPCState>;
  flags: Record<string, boolean>;
  stats: Record<string, number>;
  pacing: PacingState;
  discovered_clues: string[];
  time_of_day: string;
}

export interface RunState {
  id: string;
  campaign_id: string;
  seed: number;
  turn_count: number;
  is_complete: boolean;
  current_state: WorldState;
  created_at: string;
}

export interface StateDiffEntry {
  field: string;
  old_value: unknown;
  new_value: unknown;
}

export interface ClueTriple {
  subject: string;
  predicate: string;
  object: string | number;
  confidence: number;
  kind: "FACT" | "RUMOR";
}

export interface ClueInfo {
  id: string;
  name: string;
  description: string;
  triples: ClueTriple[];
}

export interface ContradictionInfo {
  subject: string;
  predicate: string;
  existing_value: unknown;
  new_value: unknown;
  resolution: string;
}

export interface GameEvent {
  type: string;
  description: string;
  data: Record<string, unknown>;
}

export interface EngineDecision {
  accepted: boolean;
  reason_code: string;
  reason_message: string;
  events: GameEvent[];
  state_patch: Record<string, unknown>;
  new_clues: Array<{ id: string; name: string; description: string }>;
  tension_delta: number;
  check_result: [boolean, number] | null;
}

export interface InspectorPayload {
  planner_output: Record<string, unknown>;
  engine_decision: EngineDecision;
  state_diff: StateDiffEntry[];
  new_clues: ClueInfo[];
  contradictions: ContradictionInfo[];
  tension: number;
  tier: number;
  narrator_request: Record<string, unknown>;
}

export interface Turn {
  turn_number: number;
  player_input: string;
  narrator_response: string;
  inspector?: InspectorPayload;
  created_at: string;
}

export interface TurnResponse {
  narration: string;
  inspector: InspectorPayload;
  turn_number: number;
}
