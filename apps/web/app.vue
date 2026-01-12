<script setup lang="ts">
useHead({
  htmlAttrs: {
    class: "dark",
  },
  bodyAttrs: {
    class: "bg-abyss-950 text-drift-100 antialiased",
  },
});
</script>

<template>
  <NuxtLayout>
    <NuxtPage />
  </NuxtLayout>
</template>

<style>
html {
  scroll-behavior: smooth;
}

body {
  min-height: 100vh;
}

::-webkit-scrollbar {
  width: 8px;
  height: 8px;
}

::-webkit-scrollbar-track {
  background: #111a20;
}

::-webkit-scrollbar-thumb {
  background: #324556;
  border-radius: 4px;
}

::-webkit-scrollbar-thumb:hover {
  background: #2dd4bf;
}

::selection {
  background: rgba(45, 212, 191, 0.3);
}
</style>
