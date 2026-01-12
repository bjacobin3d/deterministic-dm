/**
 * StoryTranscript displays the scrollable game narrative history.
 * Shows player inputs and narrator responses in a chat-like format.
 * Auto-scrolls to the latest content when new turns are added.
 */
<script setup lang="ts">
import type { Turn } from "~/types/game";

interface Props {
  /** Array of completed game turns to display */
  turns: Turn[];
  /** Whether a turn is currently being processed */
  isLoading: boolean;
}

const props = defineProps<Props>();
const transcriptEl = ref<HTMLElement | null>(null);

/**
 * Auto-scroll to bottom when new turns are added.
 */
watch(
  () => props.turns.length,
  () => {
    nextTick(() => {
      if (transcriptEl.value) {
        transcriptEl.value.scrollTop = transcriptEl.value.scrollHeight;
      }
    });
  }
);
</script>

<template>
  <div ref="transcriptEl" class="flex-1 overflow-y-auto p-6 space-y-6">
    <div
      v-if="turns.length === 0 && !isLoading"
      class="h-full flex items-center justify-center"
    >
      <p class="text-drift-400 font-serif italic text-center max-w-md">
        The waves lap against the shore. The radio tower's red light blinks in
        the distance. What will you do?
      </p>
    </div>

    <TransitionGroup name="turn" tag="div" class="space-y-6">
      <div
        v-for="turn in turns"
        :key="turn.turn_number"
        class="space-y-4 animate-fade-in"
      >
        <div class="flex items-start gap-3">
          <span
            class="shrink-0 w-6 h-6 rounded bg-abyss-700 flex items-center justify-center text-xs font-mono text-drift-400"
          >
            {{ turn.turn_number }}
          </span>
          <div class="flex-1 space-y-3">
            <p class="text-echo-400 font-mono text-sm">
              &gt; {{ turn.player_input }}
            </p>
            <div class="prose prose-invert max-w-none">
              <p class="text-drift-200 font-serif leading-relaxed">
                {{ turn.narrator_response }}
              </p>
            </div>
            <TurnEventBadges
              v-if="turn.inspector?.engine_decision"
              :decision="turn.inspector.engine_decision"
            />
          </div>
        </div>
      </div>
    </TransitionGroup>

    <div v-if="isLoading" class="flex items-center gap-3 text-drift-400">
      <span class="w-2 h-2 bg-echo-500 rounded-full animate-pulse" />
      <span class="font-mono text-sm">Processing...</span>
    </div>
  </div>
</template>

<style scoped>
.turn-enter-active {
  transition: all 0.4s ease-out;
}

.turn-enter-from {
  opacity: 0;
  transform: translateY(20px);
}

.prose p {
  margin: 0;
}
</style>
