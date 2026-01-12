/**
 * Game run page - the main gameplay interface.
 * Displays the story transcript, player input, and inspector panel.
 * Route param [id] specifies which game run to load.
 */
<script setup lang="ts">
import type { InspectorPayload, TurnResponse, RunState } from "~/types/game";

const route = useRoute();
const runId = computed(() => route.params.id as string);

const { run, turns, isLoading, error, submitTurn, refresh } = useGameRun(runId.value);
const { activeTab, inspectorData } = useInspector();

const playerInput = ref("");
const isSubmitting = ref(false);

/**
 * Submit the player's action to the game engine.
 * Clears input on success.
 */
async function handleSubmit() {
  if (!playerInput.value.trim() || isSubmitting.value) return;

  isSubmitting.value = true;
  try {
    await submitTurn(playerInput.value);
    playerInput.value = "";
  } finally {
    isSubmitting.value = false;
  }
}

/**
 * Handle Enter key to submit action.
 */
function handleKeydown(e: KeyboardEvent) {
  if (e.key === "Enter" && !e.shiftKey) {
    e.preventDefault();
    handleSubmit();
  }
}

onMounted(() => {
  refresh();
});
</script>

<template>
  <div class="h-screen flex flex-col">
    <header class="border-b border-abyss-700 px-6 py-4 flex items-center justify-between">
      <div class="flex items-center gap-4">
        <NuxtLink
          to="/"
          class="text-drift-400 hover:text-echo-400 transition-colors font-mono text-sm"
        >
          &larr; Exit
        </NuxtLink>
        <h1 class="text-xl font-serif">Isle of Echoes</h1>
      </div>
      <div class="flex items-center gap-4 text-sm font-mono text-drift-400">
        <span v-if="run">Turn {{ run.turn_count }}</span>
        <span v-if="run" class="text-echo-400">
          Tier {{ inspectorData?.tier || 1 }}
        </span>
      </div>
    </header>

    <div class="flex-1 flex overflow-hidden">
      <main class="flex-1 flex flex-col border-r border-abyss-700">
        <StoryTranscript :turns="turns" :is-loading="isLoading" class="flex-1" />

        <div class="border-t border-abyss-700 p-4">
          <div class="flex gap-3">
            <input
              v-model="playerInput"
              type="text"
              placeholder="What do you do?"
              :disabled="isSubmitting"
              class="flex-1 bg-abyss-800 border border-abyss-600 rounded-lg px-4 py-3 text-drift-100 font-serif placeholder-drift-400/50 focus:outline-none focus:border-echo-500 transition-colors disabled:opacity-50"
              @keydown="handleKeydown"
            />
            <button
              :disabled="isSubmitting || !playerInput.trim()"
              class="bg-echo-500/20 hover:bg-echo-500/30 border border-echo-500/50 text-echo-400 font-mono px-6 rounded-lg transition-all disabled:opacity-50 disabled:cursor-not-allowed"
              @click="handleSubmit"
            >
              {{ isSubmitting ? "..." : "Act" }}
            </button>
          </div>
        </div>
      </main>

      <aside class="w-[480px] flex flex-col bg-abyss-900/50">
        <InspectorTabs v-model="activeTab" />
        <div class="flex-1 overflow-auto p-4">
          <InspectorStateTab
            v-if="activeTab === 'state'"
            :state="run?.current_state"
            :diff="inspectorData?.state_diff"
          />
          <InspectorCluesTab
            v-else-if="activeTab === 'clues'"
            :clues="inspectorData?.new_clues"
            :discovered-count="run?.current_state?.discovered_clues?.length || 0"
          />
          <InspectorTimelineTab
            v-else-if="activeTab === 'timeline'"
            :events="inspectorData?.engine_decision?.events"
          />
          <InspectorLogsTab
            v-else-if="activeTab === 'logs'"
            :planner="inspectorData?.planner_output"
            :engine="inspectorData?.engine_decision"
            :narrator="inspectorData?.narrator_request"
          />
        </div>
      </aside>
    </div>
  </div>
</template>
