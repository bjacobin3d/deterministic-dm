<script setup lang="ts">
interface Props {
  label: string;
  value?: string | number;
  changed?: boolean;
}

defineProps<Props>();
</script>

<template>
  <div class="space-y-1">
    <div class="flex items-center gap-2">
      <h4 class="text-xs font-mono text-drift-400 uppercase tracking-wider">
        {{ label }}
      </h4>
      <span
        v-if="changed"
        class="w-1.5 h-1.5 rounded-full bg-echo-500 animate-pulse"
      />
    </div>
    <div v-if="value !== undefined" class="text-sm font-mono text-drift-200">
      {{ value }}
    </div>
    <slot v-else />
  </div>
</template>
