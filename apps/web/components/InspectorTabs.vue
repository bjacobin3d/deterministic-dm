<script setup lang="ts">
type TabId = "state" | "clues" | "timeline" | "logs";

interface Tab {
  id: TabId;
  label: string;
  icon: string;
}

const tabs: Tab[] = [
  { id: "state", label: "State", icon: "{ }" },
  { id: "clues", label: "Clues", icon: "?" },
  { id: "timeline", label: "Timeline", icon: "▸" },
  { id: "logs", label: "Logs", icon: "⌘" },
];

const model = defineModel<TabId>({ default: "state" });
</script>

<template>
  <div class="border-b border-abyss-700 flex">
    <button
      v-for="tab in tabs"
      :key="tab.id"
      :class="[
        'flex-1 px-4 py-3 text-sm font-mono transition-colors relative',
        model === tab.id
          ? 'text-echo-400'
          : 'text-drift-400 hover:text-drift-200',
      ]"
      @click="model = tab.id"
    >
      <span class="mr-2 opacity-60">{{ tab.icon }}</span>
      {{ tab.label }}
      <span
        v-if="model === tab.id"
        class="absolute bottom-0 left-0 right-0 h-0.5 bg-echo-500"
      />
    </button>
  </div>
</template>
