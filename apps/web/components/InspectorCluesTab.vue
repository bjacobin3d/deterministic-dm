<script setup lang="ts">
import type { ClueInfo } from "~/types/game";

interface Props {
  clues?: ClueInfo[];
  discoveredCount: number;
}

const props = defineProps<Props>();

const expandedClues = ref<Set<string>>(new Set());

function toggleClue(id: string) {
  if (expandedClues.value.has(id)) {
    expandedClues.value.delete(id);
  } else {
    expandedClues.value.add(id);
  }
}

/**
 * Convert snake_case or camelCase to readable text.
 */
function humanize(value: string | number): string {
  const text = String(value);
  return text
    .replace(/_/g, " ")
    .replace(/([a-z])([A-Z])/g, "$1 $2")
    .toLowerCase();
}
</script>

<template>
  <div class="space-y-4">
    <div class="flex items-center justify-between text-sm font-mono">
      <span class="text-drift-400">Discovered</span>
      <span class="text-echo-400">{{ discoveredCount }} / 10</span>
    </div>

    <div class="h-2 bg-abyss-800 rounded-full overflow-hidden">
      <div
        class="h-full bg-gradient-to-r from-echo-500 to-echo-400 transition-all duration-500"
        :style="{ width: `${(discoveredCount / 10) * 100}%` }"
      />
    </div>

    <div v-if="!clues?.length" class="text-center py-8">
      <p class="text-drift-400 font-mono text-sm">No new clues this turn</p>
    </div>

    <div v-else class="space-y-3">
      <h4 class="text-xs font-mono text-drift-400 uppercase tracking-wider">
        New This Turn
      </h4>

      <div
        v-for="clue in clues"
        :key="clue.id"
        class="bg-abyss-800 rounded-lg overflow-hidden border border-abyss-700"
      >
        <button
          class="w-full px-4 py-3 flex items-center justify-between text-left hover:bg-abyss-700/50 transition-colors"
          @click="toggleClue(clue.id)"
        >
          <span class="font-serif text-drift-100">{{ clue.name }}</span>
          <span
            class="text-drift-400 transform transition-transform"
            :class="{ 'rotate-90': expandedClues.has(clue.id) }"
          >
            ▸
          </span>
        </button>

        <Transition name="expand">
          <div v-if="expandedClues.has(clue.id)" class="px-4 pb-4 space-y-3">
            <p class="text-sm text-drift-300 font-serif">
              {{ clue.description }}
            </p>

            <div v-if="clue.triples?.length" class="space-y-2">
              <h5 class="text-xs font-mono text-drift-400 uppercase tracking-wider">
                Facts
              </h5>
              <div
                v-for="(triple, idx) in clue.triples"
                :key="idx"
                class="text-sm bg-abyss-900 rounded px-3 py-2"
              >
                <span class="text-echo-400">{{ humanize(triple.subject) }}</span>
                <span class="text-drift-400 mx-1">{{ humanize(triple.predicate) }}</span>
                <span class="text-signal-400">{{ humanize(triple.object) }}</span>
                <span
                  v-if="triple.kind === 'RUMOR'"
                  class="ml-2 text-signal-500 text-xs"
                >
                  (unverified)
                </span>
              </div>
            </div>
          </div>
        </Transition>
      </div>
    </div>
  </div>
</template>

<style scoped>
.expand-enter-active,
.expand-leave-active {
  transition: all 0.2s ease-out;
  overflow: hidden;
}

.expand-enter-from,
.expand-leave-to {
  opacity: 0;
  max-height: 0;
}

.expand-enter-to,
.expand-leave-from {
  max-height: 300px;
}
</style>
