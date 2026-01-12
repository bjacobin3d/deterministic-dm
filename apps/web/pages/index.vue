<script setup lang="ts">
const router = useRouter();
const config = useRuntimeConfig();

const isLoading = ref(false);
const error = ref<string | null>(null);
const seedInput = ref("");

async function startNewRun() {
  isLoading.value = true;
  error.value = null;

  try {
    const seed = seedInput.value ? parseInt(seedInput.value, 10) : undefined;
    const response = await $fetch<{ id: string }>(`${config.public.apiBase}/api/runs`, {
      method: "POST",
      body: {
        campaign_id: "isle_of_echoes",
        seed: isNaN(seed as number) ? undefined : seed,
      },
    });

    router.push(`/run/${response.id}`);
  } catch (e) {
    error.value = "Failed to start game. Is the server running?";
    console.error(e);
  } finally {
    isLoading.value = false;
  }
}
</script>

<template>
  <div class="min-h-screen flex flex-col items-center justify-center p-8">
    <div class="max-w-2xl w-full text-center space-y-12">
      <header class="space-y-4 animate-fade-in">
        <h1 class="text-5xl md:text-6xl font-serif font-semibold tracking-tight">
          Isle of <span class="text-echo-400">Echoes</span>
        </h1>
        <p class="text-drift-400 text-lg font-serif italic">
          A mystery where time doesn't work quite right
        </p>
      </header>

      <div
        class="bg-abyss-900/50 border border-abyss-700 rounded-lg p-8 space-y-6 animate-slide-up"
        style="animation-delay: 0.2s"
      >
        <div class="prose prose-invert max-w-none text-drift-300 font-serif">
          <p>
            You wake on a rocky shore, the wreckage of a small vessel scattered
            around you. The radio tower on the hill crackles with transmissions
            that shouldn't exist&mdash;voices speaking of events that haven't
            happened yet.
          </p>
          <p class="text-drift-400 text-sm mt-4">
            Or perhaps they already have.
          </p>
        </div>

        <div class="border-t border-abyss-700 pt-6 space-y-4">
          <div class="flex flex-col gap-2">
            <label for="seed" class="text-sm text-drift-400 font-mono">
              Seed (optional)
            </label>
            <input
              id="seed"
              v-model="seedInput"
              type="text"
              placeholder="Random"
              class="bg-abyss-800 border border-abyss-600 rounded px-4 py-2 text-drift-100 font-mono text-sm placeholder-drift-400/50 focus:outline-none focus:border-echo-500 transition-colors"
            />
          </div>

          <button
            :disabled="isLoading"
            class="w-full bg-echo-500/20 hover:bg-echo-500/30 border border-echo-500/50 text-echo-400 font-mono py-3 px-6 rounded transition-all duration-200 disabled:opacity-50 disabled:cursor-not-allowed"
            @click="startNewRun"
          >
            <span v-if="isLoading">Initializing...</span>
            <span v-else>Begin Investigation</span>
          </button>

          <p v-if="error" class="text-static-400 text-sm font-mono">
            {{ error }}
          </p>
        </div>
      </div>

      <footer
        class="text-drift-400/60 text-sm font-mono animate-fade-in"
        style="animation-delay: 0.4s"
      >
        <p>A deterministic mystery engine demonstration</p>
      </footer>
    </div>
  </div>
</template>
