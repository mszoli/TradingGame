<script>
  import { onMount } from "svelte";
  import { route, parseHash } from "./lib/stores.js";
  import Home from "./routes/Home.svelte";
  import Player from "./routes/Player.svelte";
  import Admin from "./routes/Admin.svelte";
  import Results from "./routes/Results.svelte";

  onMount(() => {
    const initial = parseHash();
    route.set(initial);
    window.addEventListener("hashchange", () => route.set(parseHash()));
  });
</script>

{#if $route.page === "home"}
  <Home />
{:else if $route.page === "player"}
  <Player code={$route.params.code} />
{:else if $route.page === "admin"}
  <Admin code={$route.params.code} token={$route.params.token} />
{:else if $route.page === "results"}
  <Results code={$route.params.code} />
{:else}
  <Home />
{/if}

<style>
  :global(*) {
    box-sizing: border-box;
    margin: 0;
    padding: 0;
  }
  :global(body) {
    font-family: "Inter", sans-serif;
    background: #0f0f13;
    color: #f0f0f5;
    min-height: 100vh;
  }
</style>
