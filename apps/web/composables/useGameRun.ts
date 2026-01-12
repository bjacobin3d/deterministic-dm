/**
 * Composable for managing game run state and API interactions.
 * Provides reactive state for the current run and turn history,
 * plus methods for submitting player actions.
 */
import type { RunState, Turn, TurnResponse, InspectorPayload } from "~/types/game";

/**
 * Manage a game run session.
 * @param runId - UUID of the game run to manage
 * @returns Reactive state and methods for gameplay
 */
export function useGameRun(runId: string) {
  const config = useRuntimeConfig();
  const { setInspectorData } = useInspector();

  const run = ref<RunState | null>(null);
  const turns = ref<Turn[]>([]);
  const isLoading = ref(false);
  const error = ref<string | null>(null);

  /**
   * Fetch current run state from the API.
   */
  async function fetchRun() {
    try {
      const data = await $fetch<RunState>(`${config.public.apiBase}/api/runs/${runId}`);
      run.value = data;
    } catch (e) {
      error.value = "Failed to load game state";
      console.error(e);
    }
  }

  /**
   * Fetch turn history from the API.
   */
  async function fetchTurns() {
    try {
      const data = await $fetch<Turn[]>(`${config.public.apiBase}/api/runs/${runId}/turns`);
      turns.value = data;
    } catch (e) {
      console.error("Failed to fetch turns:", e);
    }
  }

  /**
   * Submit a player action and process the response.
   * @param playerInput - The player's typed action
   * @returns Turn response or null on error
   */
  async function submitTurn(playerInput: string): Promise<TurnResponse | null> {
    isLoading.value = true;
    error.value = null;

    try {
      const response = await $fetch<TurnResponse>(
        `${config.public.apiBase}/api/runs/${runId}/turns`,
        {
          method: "POST",
          body: { player_input: playerInput },
        }
      );

      turns.value.push({
        turn_number: response.turn_number,
        player_input: playerInput,
        narrator_response: response.narration,
        inspector: response.inspector,
        created_at: new Date().toISOString(),
      });

      setInspectorData(response.inspector);

      await fetchRun();

      return response;
    } catch (e) {
      error.value = "Failed to submit action";
      console.error(e);
      return null;
    } finally {
      isLoading.value = false;
    }
  }

  /**
   * Refresh run state and turn history from the API.
   */
  async function refresh() {
    isLoading.value = true;
    await Promise.all([fetchRun(), fetchTurns()]);
    isLoading.value = false;
  }

  return {
    run,
    turns,
    isLoading,
    error,
    submitTurn,
    refresh,
  };
}
