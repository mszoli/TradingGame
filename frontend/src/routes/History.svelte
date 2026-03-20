<script>
  import { onMount } from "svelte";
  import { navigate } from "../lib/stores.js";

  let games = [];
  let loading = true;
  let selected = null;  // { code, ranking, ... }
  let loadingDetails = false;

  const MEDALS = ["🥇", "🥈", "🥉"];

  onMount(async () => {
    const res = await fetch("/api/games");
    games = await res.json();
    loading = false;
  });

  async function viewGame(code) {
    if (selected?.code === code) { selected = null; return; }
    loadingDetails = true;
    const res = await fetch(`/api/games/${code}/results`);
    selected = await res.json();
    loadingDetails = false;
  }

  function formatDate(iso) {
    if (!iso) return "—";
    return new Date(iso).toLocaleString();
  }

  const STATUS_LABEL = { waiting: "Waiting", active: "Active", finished: "Finished" };
</script>

<div class="page">
  <header>
    <button class="back-btn" on:click={() => navigate("home")}>← Back</button>
    <h1>Game History</h1>
  </header>

  {#if loading}
    <div class="empty">Loading…</div>
  {:else if games.length === 0}
    <div class="empty">No games recorded yet.</div>
  {:else}
    <div class="list">
      {#each games as game}
        <div class="game-row {selected?.code === game.code ? 'open' : ''}">
          <button class="game-header" on:click={() => viewGame(game.code)}>
            <span class="code">{game.code}</span>
            <span class="meta">{game.num_rounds} rounds</span>
            <span class="status {game.status}">{STATUS_LABEL[game.status] ?? game.status}</span>
            <span class="date">{formatDate(game.finished_at ?? game.created_at)}</span>
            <span class="chevron">{selected?.code === game.code ? "▲" : "▼"}</span>
          </button>

          {#if selected?.code === game.code}
            <div class="results">
              {#if loadingDetails}
                <p class="loading-txt">Loading…</p>
              {:else if selected.ranking.length === 0}
                <p class="loading-txt">No results recorded for this game.</p>
              {:else}
                <div class="ranking">
                  {#each selected.ranking as player, i}
                    <div class="rank-row {i < 3 ? 'top' : ''}">
                      <span class="medal">{MEDALS[i] ?? `#${player.rank}`}</span>
                      <span class="pname">{player.name}</span>
                      <span class="pvalue">{player.value}</span>
                    </div>
                  {/each}
                </div>
              {/if}
            </div>
          {/if}
        </div>
      {/each}
    </div>
  {/if}
</div>

<style>
  .page {
    min-height: 100vh;
    display: flex;
    flex-direction: column;
    padding: 32px 16px;
    max-width: 720px;
    margin: 0 auto;
    gap: 24px;
  }

  header {
    display: flex;
    align-items: center;
    gap: 16px;
  }

  h1 { font-size: 1.6rem; font-weight: 800; }

  .back-btn {
    background: #2a2a38;
    border: none;
    border-radius: 8px;
    color: #f0f0f5;
    cursor: pointer;
    font-family: inherit;
    font-size: 0.9rem;
    font-weight: 600;
    padding: 8px 14px;
  }

  .empty {
    color: #666;
    text-align: center;
    margin-top: 60px;
  }

  .list {
    display: flex;
    flex-direction: column;
    gap: 10px;
  }

  .game-row {
    background: #1a1a24;
    border: 1px solid #2a2a38;
    border-radius: 14px;
    overflow: hidden;
    transition: border-color 0.15s;
  }

  .game-row.open { border-color: #5b6af5; }

  .game-header {
    width: 100%;
    background: none;
    border: none;
    color: #f0f0f5;
    cursor: pointer;
    display: flex;
    align-items: center;
    gap: 12px;
    font-family: inherit;
    padding: 16px 20px;
    text-align: left;
  }

  .game-header:hover { background: #ffffff08; }

  .code {
    font-size: 1rem;
    font-weight: 800;
    letter-spacing: 2px;
    color: #5b6af5;
    min-width: 70px;
  }

  .meta { color: #888; font-size: 0.85rem; flex: 1; }

  .status {
    font-size: 0.75rem;
    font-weight: 700;
    text-transform: uppercase;
    padding: 3px 10px;
    border-radius: 6px;
  }
  .status.finished { background: #5b6af522; color: #5b6af5; }
  .status.active   { background: #10b98122; color: #10b981; }
  .status.waiting  { background: #2a2a38; color: #888; }

  .date { color: #555; font-size: 0.8rem; }

  .chevron { color: #555; font-size: 0.75rem; margin-left: auto; }

  .results {
    border-top: 1px solid #2a2a38;
    padding: 16px 20px;
  }

  .loading-txt { color: #666; font-size: 0.9rem; }

  .ranking {
    display: flex;
    flex-direction: column;
    gap: 6px;
  }

  .rank-row {
    display: grid;
    grid-template-columns: 32px 1fr 80px;
    align-items: center;
    gap: 10px;
    padding: 8px 12px;
    border-radius: 8px;
    background: #0f0f13;
    font-size: 0.9rem;
  }

  .rank-row.top { background: #5b6af510; }

  .medal { font-size: 1rem; text-align: center; }
  .pname { font-weight: 600; }
  .pvalue { font-weight: 700; text-align: right; color: #10b981; }
</style>
