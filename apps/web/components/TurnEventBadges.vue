/**
 * TurnEventBadges displays outcome badges for a game turn.
 * Shows roll results, clue discoveries, tension changes, and action failures
 * as compact, color-coded badges below the narrator response.
 */
<script setup lang="ts">
import type { EngineDecision } from "~/types/game";

interface Props {
  /** Engine decision containing outcome data for badge generation */
  decision: EngineDecision;
}

const props = defineProps<Props>();

/**
 * Maps engine reason codes to player-friendly messages.
 */
const friendlyReasons: Record<string, string> = {
  INVALID_TARGET: "Can't do that here",
  IMPOSSIBLE_ACTION: "That won't work",
  MISSING_ITEM: "You don't have that",
  LOCATION_LOCKED: "Path blocked",
  NPC_NOT_PRESENT: "No one to talk to",
  ALREADY_DONE: "Nothing new here",
  ALREADY_SEARCHED: "Nothing new here",
  SUCCESS: "",
};

/**
 * Compute badge array from decision data.
 * Includes rejection reasons, roll results, clue counts, and tension changes.
 */
const badges = computed(() => {
  const result: Array<{
    label: string;
    type: "success" | "warning" | "error" | "info";
  }> = [];

  if (!props.decision.accepted) {
    const friendlyLabel =
      friendlyReasons[props.decision.reason_code] ||
      props.decision.reason_code.replace(/_/g, " ").toLowerCase();
    result.push({
      label: friendlyLabel,
      type: "warning", // Use warning instead of error - less harsh
    });
  }

  if (props.decision.check_result) {
    const [passed, roll] = props.decision.check_result;
    result.push({
      label: `Roll: ${roll} ${passed ? "PASS" : "FAIL"}`,
      type: passed ? "success" : "warning",
    });
  }

  if (props.decision.new_clues?.length) {
    result.push({
      label: `+${props.decision.new_clues.length} clue${
        props.decision.new_clues.length > 1 ? "s" : ""
      }`,
      type: "info",
    });
  }

  if (props.decision.tension_delta > 0) {
    result.push({
      label: `Tension +${props.decision.tension_delta}`,
      type: "warning",
    });
  }

  return result;
});

const badgeClasses: Record<string, string> = {
  success: "bg-echo-500/20 text-echo-400 border-echo-500/30",
  warning: "bg-signal-500/20 text-signal-400 border-signal-500/30",
  error: "bg-static-500/20 text-static-400 border-static-500/30",
  info: "bg-abyss-600/50 text-drift-300 border-abyss-500/30",
};
</script>

<template>
  <div v-if="badges.length" class="flex flex-wrap gap-2">
    <span
      v-for="(badge, index) in badges"
      :key="index"
      :class="[
        'px-2 py-0.5 text-xs font-mono rounded border',
        badgeClasses[badge.type],
      ]"
    >
      {{ badge.label }}
    </span>
  </div>
</template>
