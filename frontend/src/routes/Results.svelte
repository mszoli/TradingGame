<script>
  import { onMount, onDestroy, tick } from "svelte";
  import { Chart, registerables } from "chart.js";
  import socket from "../lib/socket.js";

  Chart.register(...registerables);

  export let code;

  let state = null;
  let connected = false;
  let chartCanvas;
  let chart = null;

  onMount(() => {
    socket.on("connect", () => {
      connected = true;
      socket.emit("join_results", { game_code: code });
    });
    socket.on("disconnect", () => { connected = false; });
    socket.on("results_state", async (data) => {
      state = data;
      await tick();
      updateChart(data);
    });

    socket.connect();
    return () => socket.off("connect").off("disconnect").off("results_state");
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
              backgroundColor: "rgba(59,130,246,0.08)",
              tension: 0.4,
              fill: true,
              pointRadius: 4,
              pointBackgroundColor: "#3b82f6",
            },
            {
              label: "Stock 2",
              data: data.price_history2,
              borderColor: "#10b981",
              backgroundColor: "rgba(16,185,129,0.08)",
              tension: 0.4,
              fill: true,
              pointRadius: 4,
              pointBackgroundColor: "#10b981",
            },
          ],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          animation: { duration: 400 },
          scales: {
            x: { grid: { color: "#2a2a38" }, ticks: { color: "#888", font: { size: 13 } } },
            y: { grid: { color: "#2a2a38" }, ticks: { color: "#888", font: { size: 13 } } },
          },
          plugins: {
            legend: { labels: { color: "#f0f0f5", font: { size: 13 } } },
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

  const MEDALS = ["🥇", "🥈", "🥉"];
</script>

<div class="page">
  <header>
    <div class="logo">📈 Trading Game</div>
    <div class="header-right">
      <span class="code-badge">{code}</span>
      {#if state}
        <span class="round-info">Round {state.round} / {state.num_rounds}</span>
      {/if}
      {#if !connected}<span class="warn">Reconnecting…</span>{/if}
    </div>
  </header>

  {#if state}
    <div class="content">
      <!-- Chart -->
      <div class="card chart-card">
        <h3>Price History</h3>
        <div class="chart-wrap">
          <canvas bind:this={chartCanvas}></canvas>
        </div>
      </div>

      <!-- Leaderboard -->
      <div class="card leaderboard-card">
        <h3>Leaderboard</h3>
        {#if state.ranking.length === 0}
          <p class="empty">Game hasn't started yet.</p>
        {:else}
          <div class="ranking-list">
            {#each state.ranking as player, i}
              <div class="ranking-row {i < 3 ? 'top' : ''}">
                <span class="medal">{MEDALS[i] ?? `#${i + 1}`}</span>
                <span class="rname">
                  {player.name}
                  <span class="stocks">(<span class="s1">{player.stock1 ?? 0}</span> / <span class="s2">{player.stock2 ?? 0}</span>)</span>
                </span>
                <span class="rvalue">{player.value}</span>
              </div>
            {/each}
          </div>
        {/if}
      </div>
    </div>
  {:else}
    <div class="loading">Connecting…</div>
  {/if}
</div>

<style>
  .page {
    min-height: 100vh;
    display: flex;
    flex-direction: column;
    padding: 20px 32px;
    gap: 20px;
  }

  header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 8px;
    padding-bottom: 16px;
    border-bottom: 1px solid #2a2a38;
  }

  .logo { font-size: 1.5rem; font-weight: 800; }

  .header-right {
    display: flex;
    align-items: center;
    gap: 12px;
  }

  .code-badge {
    background: #2a2a38;
    border-radius: 8px;
    padding: 4px 14px;
    font-weight: 700;
    letter-spacing: 3px;
  }

  .round-info { color: #aaa; }
  .warn { color: #f59e0b; font-size: 0.85rem; }

  .content {
    display: flex;
    gap: 20px;
    flex: 1;
  }

  .card {
    background: #1a1a24;
    border: 1px solid #2a2a38;
    border-radius: 16px;
    padding: 24px;
  }

  h3 {
    font-size: 0.8rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 1px;
    color: #888;
    margin-bottom: 16px;
  }

  .chart-card {
    flex: 3;
    display: flex;
    flex-direction: column;
  }

  .chart-wrap {
    flex: 1;
    min-height: 300px;
    position: relative;
  }

  .leaderboard-card {
    flex: 1;
    min-width: 240px;
  }

  .ranking-list {
    display: flex;
    flex-direction: column;
    gap: 8px;
  }

  .ranking-row {
    display: grid;
    grid-template-columns: 40px 1fr auto;
    align-items: center;
    gap: 10px;
    padding: 10px 12px;
    border-radius: 10px;
    background: #0f0f13;
    font-size: 0.95rem;
  }

  .ranking-row.top {
    background: #1e1e2e;
    border: 1px solid #2a2a38;
  }

  .medal { font-size: 1.2rem; text-align: center; }
  .rname { font-weight: 600; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .stocks { font-weight: 700; font-size: 0.95rem; color: #aaa; }
  .s1 { color: #3b82f6; }
  .s2 { color: #10b981; }
  .rvalue { font-weight: 800; color: #10b981; }

  .empty { color: #666; }
  .loading {
    flex: 1;
    display: flex;
    align-items: center;
    justify-content: center;
    color: #666;
    font-size: 1.1rem;
  }
</style>
