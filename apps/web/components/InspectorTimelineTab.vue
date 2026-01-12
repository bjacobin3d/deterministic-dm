<script setup lang="ts">
import type { GameEvent } from "~/types/game";

interface Props {
  events?: GameEvent[];
}

const props = defineProps<Props>();

const eventTypeIcons: Record<string, string> = {
  MOVED: "→",
  ITEM_FOUND: "+",
  CLUE_DISCOVERED: "?",
  NPC_INTERACTION: "💬",
  CHECK_PASSED: "✓",
  CHECK_FAILED: "✗",
  ACTION_REJECTED: "⛔",
  TIME_ADVANCED: "◷",
  FLAG_SET: "⚑",
};

const eventTypeColors: Record<string, string> = {
  MOVED: "text-echo-400",
  ITEM_FOUND: "text-signal-400",
  CLUE_DISCOVERED: "text-echo-300",
  NPC_INTERACTION: "text-drift-200",
  CHECK_PASSED: "text-echo-500",
  CHECK_FAILED: "text-static-400",
  ACTION_REJECTED: "text-static-500",
  TIME_ADVANCED: "text-drift-400",
  FLAG_SET: "text-signal-300",
};
</script>

<template>
  <div class="space-y-4">
    <div v-if="!events?.length" class="text-center py-8">
      <p class="text-drift-400 font-mono text-sm">No events this turn</p>
    </div>

    <div v-else class="space-y-1">
      <div
        v-for="(event, index) in events"
        :key="index"
        class="flex items-start gap-3 py-2"
      >
        <span
          :class="[
            'shrink-0 w-6 h-6 rounded bg-abyss-800 flex items-center justify-center text-sm',
            eventTypeColors[event.type] || 'text-drift-400',
          ]"
        >
          {{ eventTypeIcons[event.type] || "•" }}
        </span>

        <div class="flex-1 min-w-0">
          <p class="text-sm text-drift-200 font-mono">
            {{ event.description }}
          </p>
          <div
            v-if="Object.keys(event.data || {}).length"
            class="mt-1 text-xs text-drift-400 font-mono truncate"
          >
            {{ JSON.stringify(event.data) }}
          </div>
        </div>
      </div>
    </div>
  </div>
</template>
