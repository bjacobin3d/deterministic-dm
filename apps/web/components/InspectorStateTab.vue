/**
 * InspectorStateTab displays the current game world state.
 * Shows location, time, inventory, stats, tension, and active flags.
 * Highlights fields that changed during the most recent turn.
 */
<script setup lang="ts">
import type { WorldState, StateDiffEntry } from "~/types/game";

interface Props {
  /** Current world state snapshot */
  state?: WorldState;
  /** Array of state changes from the last turn */
  diff?: StateDiffEntry[];
}

const props = defineProps<Props>();

/**
 * Convert snake_case IDs to readable Title Case.
 */
function humanize(id: string): string {
  return id
    .split("_")
    .map((word) => word.charAt(0).toUpperCase() + word.slice(1))
    .join(" ");
}

/**
 * Format a value for human-readable display.
 */
function formatValue(value: unknown): string {
  if (value === null || value === undefined) return "—";
  if (typeof value === "boolean") return value ? "Yes" : "No";
  if (typeof value === "number") return value.toString();
  if (typeof value === "string") return humanize(value);
  if (Array.isArray(value)) {
    if (value.length === 0) return "none";
    return value.map((v) => humanize(String(v))).join(", ");
  }
  if (typeof value === "object" && value !== null) {
    const obj = value as Record<string, unknown>;
    // Special case for pacing object
    if ("tension" in obj && "tier" in obj) {
      return `Tension ${obj.tension}, Tier ${obj.tier}`;
    }
    // Special case for NPC states - just show names
    if (Object.values(obj).every((v) => typeof v === "object" && v !== null)) {
      return Object.keys(obj).map(humanize).join(", ");
    }
    // Generic object formatting with recursive call
    return Object.entries(obj)
      .map(([k, v]) => `${humanize(k)}: ${typeof v === "object" ? "..." : v}`)
      .join(", ");
  }
  return String(value);
}

const formattedState = computed(() => {
  if (!props.state) return null;

  return {
    location: humanize(props.state.location_id),
    time: humanize(props.state.time_of_day),
    inventory: props.state.inventory.length
      ? props.state.inventory.map(humanize)
      : ["(empty)"],
    stats: props.state.stats,
    tension: `${props.state.pacing.tension}/100 (Tier ${props.state.pacing.tier})`,
    flags: Object.entries(props.state.flags)
      .filter(([_, v]) => v)
      .map(([k]) => humanize(k)),
  };
});

/**
 * Check if a field was modified in the last turn.
 */
function isChanged(field: string): boolean {
  return props.diff?.some((d) => d.field === field) || false;
}

/**
 * Get the before/after values for a changed field.
 */
function getDiffValue(field: string): { old: unknown; new: unknown } | null {
  const entry = props.diff?.find((d) => d.field === field);
  return entry ? { old: entry.old_value, new: entry.new_value } : null;
}

/**
 * Format diff entries for readable display.
 */
const formattedDiff = computed(() => {
  if (!props.diff?.length) return [];

  return props.diff.map((entry) => ({
    label: humanize(entry.field),
    oldValue: formatValue(entry.old_value),
    newValue: formatValue(entry.new_value),
  }));
});
</script>

<template>
  <div class="space-y-4">
    <div v-if="!state" class="text-drift-400 font-mono text-sm text-center py-8">
      No state data available
    </div>

    <template v-else>
      <StateSection
        label="Location"
        :value="formattedState?.location"
        :changed="isChanged('location_id')"
      />

      <StateSection
        label="Time"
        :value="formattedState?.time"
        :changed="isChanged('time_of_day')"
      />

      <StateSection label="Inventory" :changed="isChanged('inventory')">
        <ul class="text-sm font-mono">
          <li
            v-for="item in formattedState?.inventory"
            :key="item"
            class="text-drift-200"
          >
            {{ item }}
          </li>
        </ul>
      </StateSection>

      <StateSection label="Stats" :changed="isChanged('stats')">
        <div class="grid grid-cols-3 gap-2 text-sm font-mono">
          <div
            v-for="(value, key) in formattedState?.stats"
            :key="key"
            class="bg-abyss-800 rounded px-2 py-1"
          >
            <span class="text-drift-400">{{ key }}:</span>
            <span class="text-echo-400 ml-1">{{ value }}</span>
          </div>
        </div>
      </StateSection>

      <StateSection
        label="Tension"
        :value="formattedState?.tension"
        :changed="isChanged('pacing')"
      />

      <StateSection
        v-if="formattedState?.flags.length"
        label="Flags"
        :changed="isChanged('flags')"
      >
        <div class="flex flex-wrap gap-1">
          <span
            v-for="flag in formattedState.flags"
            :key="flag"
            class="bg-abyss-700 text-drift-300 text-xs font-mono px-2 py-0.5 rounded"
          >
            {{ flag }}
          </span>
        </div>
      </StateSection>

      <div v-if="formattedDiff.length" class="mt-6 pt-4 border-t border-abyss-700">
        <h4 class="text-xs font-mono text-drift-400 uppercase tracking-wider mb-3">
          Changes This Turn
        </h4>
        <div class="space-y-2">
          <div
            v-for="(entry, index) in formattedDiff"
            :key="index"
            class="text-sm"
          >
            <span class="text-drift-400 font-medium">{{ entry.label }}:</span>
            <span class="text-static-400 line-through ml-2">
              {{ entry.oldValue }}
            </span>
            <span class="text-drift-500 mx-1">→</span>
            <span class="text-echo-400">
              {{ entry.newValue }}
            </span>
          </div>
        </div>
      </div>
    </template>
  </div>
</template>
