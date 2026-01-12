/**
 * Composable for managing the inspector panel state.
 * The inspector shows debugging data: world state, clues, timeline, and logs.
 * State is shared across components via module-level refs.
 */
import type { InspectorPayload } from "~/types/game";

type InspectorTab = "state" | "clues" | "timeline" | "logs";

const activeTab = ref<InspectorTab>("state");
const inspectorData = ref<InspectorPayload | null>(null);

/**
 * Manage inspector panel state.
 * @returns Reactive state and methods for the inspector UI
 */
export function useInspector() {
  /**
   * Switch the active inspector tab.
   */
  function setActiveTab(tab: InspectorTab) {
    activeTab.value = tab;
  }

  /**
   * Update inspector data from a turn response.
   */
  function setInspectorData(data: InspectorPayload) {
    inspectorData.value = data;
  }

  /**
   * Clear inspector data (e.g., on game reset).
   */
  function clearInspectorData() {
    inspectorData.value = null;
  }

  return {
    activeTab,
    inspectorData,
    setActiveTab,
    setInspectorData,
    clearInspectorData,
  };
}
