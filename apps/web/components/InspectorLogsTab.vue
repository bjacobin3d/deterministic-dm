<script setup lang="ts">
import type { EngineDecision } from "~/types/game";

interface Props {
  planner?: Record<string, unknown>;
  engine?: EngineDecision;
  narrator?: Record<string, unknown>;
}

const props = defineProps<Props>();

const expandedSections = ref<Set<string>>(new Set(["engine"]));

function toggleSection(id: string) {
  if (expandedSections.value.has(id)) {
    expandedSections.value.delete(id);
  } else {
    expandedSections.value.add(id);
  }
}

function formatJson(obj: unknown): string {
  return JSON.stringify(obj, null, 2);
}

const sections = computed(() => [
  {
    id: "planner",
    label: "Planner Output",
    data: props.planner,
    description: "LLM interpretation of player intent",
  },
  {
    id: "engine",
    label: "Engine Decision",
    data: props.engine,
    description: "Rules engine validation and resolution",
    highlight: props.engine?.accepted === false,
  },
  {
    id: "narrator",
    label: "Narrator Request",
    data: props.narrator,
    description: "Context sent to narrator LLM",
  },
]);
</script>

<template>
  <div class="space-y-3">
    <div v-if="!planner && !engine && !narrator" class="text-center py-8">
      <p class="text-drift-400 font-mono text-sm">No log data available</p>
    </div>

    <div
      v-for="section in sections"
      v-else
      :key="section.id"
      class="bg-abyss-800 rounded-lg overflow-hidden border"
      :class="[
        section.highlight
          ? 'border-static-500/50'
          : 'border-abyss-700',
      ]"
    >
      <button
        class="w-full px-4 py-3 flex items-center justify-between text-left hover:bg-abyss-700/50 transition-colors"
        @click="toggleSection(section.id)"
      >
        <div>
          <span class="font-mono text-sm text-drift-100">
            {{ section.label }}
          </span>
          <span
            v-if="section.highlight"
            class="ml-2 text-xs text-static-400"
          >
            REJECTED
          </span>
        </div>
        <span
          class="text-drift-400 transform transition-transform text-sm"
          :class="{ 'rotate-90': expandedSections.has(section.id) }"
        >
          ▸
        </span>
      </button>

      <Transition name="expand">
        <div
          v-if="expandedSections.has(section.id) && section.data"
          class="px-4 pb-4"
        >
          <p class="text-xs text-drift-400 mb-2">
            {{ section.description }}
          </p>
          <pre
            class="text-xs font-mono text-drift-300 bg-abyss-900 rounded p-3 overflow-x-auto whitespace-pre-wrap break-words"
          >{{ formatJson(section.data) }}</pre>
        </div>
      </Transition>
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
  max-height: 500px;
}
</style>
