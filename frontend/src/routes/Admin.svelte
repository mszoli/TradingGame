<script>
  import { onMount, onDestroy, tick } from "svelte";
  import { Chart, registerables } from "chart.js";
  import socket from "../lib/socket.js";
  import { navigate } from "../lib/stores.js";

  Chart.register(...registerables);

  export let code;
  export let token;

  let state = null;
  let error = "";
  let connected = false;
  let chartCanvas;
  let chart = null;

  onMount(() => {
    socket.on("connect", () => {
      connected = true;
      socket.emit("join_admin", { game_code: code, token });
    });
    socket.on("disconnect", () => { connected = false; });
    socket.on("admin_state", async (data) => {
      state = data;
      error = "";
      await tick();
      updateChart(data);
      if (data.status === "finished") {
        setTimeout(() => navigate("results", { code }), 2000);
      }
    });
    socket.on("error", (data) => { error = data.message; });

    socket.connect();
    return () => socket.off("connect").off("disconnect").off("admin_state").off("error");
  });

  onDestroy(() => {
    chart?.destroy();
    socket.disconnect();
  });

  function updateChart(data) {
    if (!chartCanvas) return;
    const labels = data.price_history1.map((_, i) => i === 0 ? "Start" : `R${i}`);
    if (!chart) {
      chart = new Chart(chartCanvas, {
        type: "line",
        data: {
          labels,
          datasets: [
            {
              label: "Stock 1",
              data: data.price_history1,
              borderColor: "#3b82f6",
              backgroundColor: "rgba(59,130,246,0.1)",
              tension: 0.3,
              fill: true,
              pointRadius: 3,
            },
            {
              label: "Stock 2",
              data: data.price_history2,
              borderColor: "#10b981",
              backgroundColor: "rgba(16,185,129,0.1)",
              tension: 0.3,
              fill: true,
              pointRadius: 3,
            },
          ],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          animation: { duration: 300 },
          scales: {
            x: { grid: { color: "#2a2a38" }, ticks: { color: "#888" } },
            y: { grid: { color: "#2a2a38" }, ticks: { color: "#888" } },
          },
          plugins: {
            legend: { labels: { color: "#f0f0f5" } },
          },
        },
      });
    } else {
      chart.data.labels = labels;
      chart.data.datasets[0].data = data.price_history1;
      chart.data.datasets[1].data = data.price_history2;
      chart.update();
    }
  }

  function startGame() {
    socket.emit("admin_start_game", {});
  }

  function endRound() {
    socket.emit("admin_end_round", {});
  }

  function resetGame() {
    if (confirm("Reset the game? All progress will be lost.")) {
      socket.emit("admin_reset_game", {});
    }
  }

  function kickPlayer(name) {
    if (confirm(`Remove ${name} from the game? They won't be able to rejoin.`)) {
      socket.emit("admin_kick_player", { player_name: name });
    }
  }

  $: actedCount = state ? state.players.filter(p => p.acted).length : 0;
  $: totalCount = state ? state.players.length : 0;
  $: sortedPlayers = state
    ? [...state.players].sort((a, b) => b.value - a.value)
    : [];
</script>

<div class="page">
  <header>
    <div class="header-left">
      <span class="logo">📈 Admin</span>
      <span class="code-badge">{code}</span>
      {#if !connected}<span class="warn-badge">Reconnecting…</span>{/if}
    </div>
    <div class="header-right">
      {#if state}
        <span class="status-badge {state.status}">{state.status}</span>
        <span class="round-label">Round {state.round} / {state.num_rounds}</span>
      {/if}
    </div>
  </header>

  {#if error}
    <div class="alert">{error}</div>
  {/if}

  {#if state}
    <div class="dashboard">
      <!-- LEFT COLUMN -->
      <div class="left-col">
        <!-- Controls -->
        <div class="card controls">
          <h3>Controls</h3>
          <div class="ctrl-row">
            {#if state.status === "waiting"}
              <button class="btn green" on:click={startGame} disabled={totalCount === 0}>
                ▶ Start Game ({totalCount} players)
              </button>
            {:else if state.status === "active"}
              <button class="btn blue" on:click={endRound}>
                ⏭ End Round ({actedCount}/{totalCount} acted)
              </button>
            {:else}
              <span class="finished-label">🏁 Game Finished</span>
              <button class="btn blue" on:click={() => navigate("results", { code })}>View Results →</button>
            {/if}
            <button class="btn red" on:click={resetGame}>↺ Reset</button>
          </div>
        </div>

        <!-- Price Card -->
        <div class="card prices">
          <h3>Current Prices</h3>
          <div class="price-row">
            <div class="price-item blue">
              <span class="price-label">Stock 1</span>
              <span class="price-val">{state.price1}</span>
            </div>
            <div class="price-item green">
              <span class="price-label">Stock 2</span>
              <span class="price-val">{state.price2}</span>
            </div>
          </div>
        </div>

        <!-- Chart -->
        <div class="card chart-card">
          <h3>Price History</h3>
          <div class="chart-wrap">
            <canvas bind:this={chartCanvas}></canvas>
          </div>
        </div>
      </div>

      <!-- RIGHT COLUMN: Player List -->
      <div class="right-col">
        <div class="card players-card">
          <h3>Players <span class="count">({totalCount})</span></h3>
          {#if sortedPlayers.length === 0}
            <p class="empty">No players yet. Share the code: <b>{code}</b></p>
          {:else}
            <div class="player-list">
              {#each sortedPlayers as player, i}
                <div class="player-row {player.acted ? 'acted' : ''}">
                  <span class="rank">#{i + 1}</span>
                  <span class="pname">{player.name}</span>
                  <span class="pvalue">{player.value > 0 ? player.value : "—"}</span>
                  <span class="pholdings">
                    {#if state.status === "active"}
                      (<span class="h1">{player.stock1}</span> / <span class="h2">{player.stock2}</span>)
                    {/if}
                  </span>
                  <span class="acted-dot {player.acted ? 'yes' : 'no'}">
                    {player.acted ? "✓" : "○"}
                  </span>
                  <button class="kick-btn" title="Remove {player.name}" on:click={() => kickPlayer(player.name)}>×</button>
                </div>
              {/each}
            </div>
          {/if}
        </div>
      </div>
    </div>
  {:else}
    <div class="loading">Connecting to game…</div>
  {/if}
</div>

<style>
  .page {
    min-height: 100vh;
    display: flex;
    flex-direction: column;
    padding: 16px 24px;
    gap: 16px;
  }

  header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 8px;
    padding-bottom: 12px;
    border-bottom: 1px solid #2a2a38;
  }

  .header-left, .header-right {
    display: flex;
    align-items: center;
    gap: 12px;
  }

  .logo { font-size: 1.3rem; font-weight: 800; }

  .code-badge {
    background: #2a2a38;
    border-radius: 8px;
    padding: 4px 12px;
    font-weight: 700;
    letter-spacing: 3px;
    font-size: 1rem;
  }

  .warn-badge {
    background: #f59e0b22;
    color: #f59e0b;
    border-radius: 8px;
    padding: 4px 10px;
    font-size: 0.8rem;
  }

  .status-badge {
    border-radius: 8px;
    padding: 4px 12px;
    font-size: 0.8rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 1px;
  }
  .status-badge.waiting { background: #2a2a38; color: #aaa; }
  .status-badge.active { background: #10b98122; color: #10b981; }
  .status-badge.finished { background: #5b6af522; color: #5b6af5; }

  .round-label { color: #aaa; font-size: 0.9rem; }

  .alert {
    background: #f8717122;
    border: 1px solid #f87171;
    border-radius: 10px;
    color: #f87171;
    padding: 10px 16px;
    font-size: 0.9rem;
  }

  .dashboard {
    display: flex;
    gap: 16px;
    flex: 1;
  }

  .left-col {
    display: flex;
    flex-direction: column;
    gap: 16px;
    flex: 2;
    min-width: 0;
  }

  .right-col {
    flex: 1;
    min-width: 260px;
  }

  .card {
    background: #1a1a24;
    border: 1px solid #2a2a38;
    border-radius: 16px;
    padding: 20px;
  }

  h3 {
    font-size: 0.85rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 1px;
    color: #888;
    margin-bottom: 14px;
  }

  .controls .ctrl-row {
    display: flex;
    gap: 10px;
    flex-wrap: wrap;
  }

  .btn {
    border: none;
    border-radius: 10px;
    cursor: pointer;
    font-family: inherit;
    font-size: 0.95rem;
    font-weight: 600;
    padding: 10px 20px;
    transition: opacity 0.15s, transform 0.1s;
  }
  .btn:active { transform: scale(0.97); }
  .btn:disabled { opacity: 0.4; cursor: not-allowed; }
  .btn.green { background: #10b981; color: #fff; }
  .btn.blue { background: #3b82f6; color: #fff; }
  .btn.red { background: #2a2a38; color: #f87171; }

  .finished-label { color: #5b6af5; font-weight: 700; }

  .price-row { display: flex; gap: 16px; }

  .price-item {
    flex: 1;
    border-radius: 12px;
    padding: 16px;
    display: flex;
    flex-direction: column;
    gap: 4px;
  }
  .price-item.blue { background: rgba(59,130,246,0.1); border: 1px solid #3b82f640; }
  .price-item.green { background: rgba(16,185,129,0.1); border: 1px solid #10b98140; }

  .price-label { font-size: 0.75rem; font-weight: 600; color: #aaa; text-transform: uppercase; }
  .price-val { font-size: 2rem; font-weight: 800; }
  .price-item.blue .price-val { color: #3b82f6; }
  .price-item.green .price-val { color: #10b981; }

  .chart-card { flex: 1; }
  .chart-wrap { height: 220px; position: relative; }

  .players-card { height: 100%; }

  .empty { color: #666; font-size: 0.9rem; }

  .player-list {
    display: flex;
    flex-direction: column;
    gap: 6px;
    max-height: calc(100vh - 240px);
    overflow-y: auto;
  }

  .player-row {
    display: grid;
    grid-template-columns: 28px 1fr 60px 70px 24px 22px;
    align-items: center;
    gap: 8px;
    padding: 8px 10px;
    border-radius: 8px;
    background: #0f0f13;
    font-size: 0.85rem;
    transition: background 0.2s;
  }

  .player-row.acted { background: #10b98110; }

  .rank { color: #666; font-size: 0.75rem; }
  .pname { font-weight: 600; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .pvalue { font-weight: 700; text-align: right; }
  .pholdings { font-size: 0.9rem; font-weight: 700; }
  .h1 { color: #3b82f6; }
  .h2 { color: #10b981; }

  .acted-dot { text-align: center; font-size: 0.9rem; }
  .acted-dot.yes { color: #10b981; }
  .acted-dot.no { color: #444; }

  .kick-btn {
    background: none;
    border: none;
    color: #555;
    cursor: pointer;
    font-size: 1.1rem;
    line-height: 1;
    padding: 2px 4px;
    border-radius: 6px;
    transition: color 0.15s, background 0.15s;
  }
  .kick-btn:hover { color: #f87171; background: #f8717118; }

  .count { color: #666; font-weight: 400; }

  .loading {
    flex: 1;
    display: flex;
    align-items: center;
    justify-content: center;
    color: #666;
  }
</style>
