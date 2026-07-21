<script>
  import { navigate } from "../lib/stores.js";

  let numRounds = 10;
  let creating = false;
  let createError = "";
  let createdGame = null;

  async function createGame() {
    creating = true;
    createError = "";
    createdGame = null;
    try {
      const res = await fetch("/api/games", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ num_rounds: numRounds }),
      });
      if (!res.ok) throw new Error((await res.json()).detail || "Failed");
      createdGame = await res.json();
    } catch (e) {
      createError = e.message;
    } finally {
      creating = false;
    }
  }

  function goToAdmin() {
    navigate("admin", { code: createdGame.code, token: createdGame.admin_token });
  }
</script>

<div class="page">
  <header>
    <div class="logo">📈 Admin Panel</div>
  </header>

  <div class="card">
    <h2>Create a Game</h2>
    <p class="sub">Set up a new session for your classroom.</p>

    <label for="num-rounds">Number of Rounds</label>
    <input id="num-rounds" type="number" min="1" max="1000" bind:value={numRounds} />

    {#if createError}<p class="error">{createError}</p>{/if}

    {#if !createdGame}
      <button class="btn primary" on:click={createGame} disabled={creating}>
        {creating ? "Creating…" : "Create Game"}
      </button>
    {:else}
      <div class="created-box">
        <div class="game-code">{createdGame.code}</div>
        <p class="created-label">Share this code with players</p>
        <img class="qr" src={createdGame.qr_url} alt="QR code" />
        <p class="created-label">or scan QR code</p>
        <button class="btn primary" on:click={goToAdmin}>Open Admin Panel →</button>
        <button class="btn secondary" on:click={() => { createdGame = null; }}>Create Another</button>
      </div>
    {/if}
  </div>

  <button class="history-btn" on:click={() => navigate("history")}>📋 View Game History</button>
</div>

<style>
  .page {
    min-height: 100vh;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    padding: 48px 16px;
    gap: 20px;
  }

  header {
    display: flex;
    align-items: center;
    gap: 16px;
  }

  .logo { font-size: 1.5rem; font-weight: 800; }

  .card {
    background: #1a1a24;
    border: 1px solid #2a2a38;
    border-radius: 16px;
    padding: 32px;
    width: 100%;
    max-width: 380px;
    display: flex;
    flex-direction: column;
    gap: 12px;
  }

  h2 { font-size: 1.3rem; font-weight: 700; }
  .sub { color: #888; font-size: 0.9rem; margin-bottom: 4px; }

  label {
    font-size: 0.8rem;
    font-weight: 600;
    color: #aaa;
    text-transform: uppercase;
    letter-spacing: 0.5px;
  }

  input {
    background: #0f0f13;
    border: 1px solid #333;
    border-radius: 8px;
    color: #f0f0f5;
    font-size: 1rem;
    font-family: inherit;
    padding: 10px 14px;
    outline: none;
    transition: border-color 0.15s;
  }
  input:focus { border-color: #5b6af5; }

  .btn {
    border: none;
    border-radius: 10px;
    cursor: pointer;
    font-family: inherit;
    font-size: 1rem;
    font-weight: 600;
    padding: 12px 20px;
    margin-top: 4px;
    transition: opacity 0.15s, transform 0.1s;
  }
  .btn:active { transform: scale(0.97); }
  .btn:disabled { opacity: 0.5; cursor: not-allowed; }
  .btn.primary { background: #5b6af5; color: #fff; }
  .btn.secondary { background: #2a2a38; color: #f0f0f5; }

  .error { color: #f87171; font-size: 0.85rem; }

  .created-box {
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 8px;
    margin-top: 4px;
  }

  .game-code {
    font-size: 2.5rem;
    font-weight: 800;
    letter-spacing: 6px;
    color: #5b6af5;
  }

  .created-label { color: #888; font-size: 0.85rem; }

  .qr {
    width: 160px;
    height: 160px;
    border-radius: 8px;
    background: #fff;
    padding: 6px;
  }

  .history-btn {
    background: #1a1a24;
    border: 1px solid #2a2a38;
    border-radius: 10px;
    color: #888;
    cursor: pointer;
    font-family: inherit;
    font-size: 0.85rem;
    font-weight: 600;
    padding: 8px 18px;
    transition: color 0.15s, border-color 0.15s;
  }
  .history-btn:hover { color: #f0f0f5; border-color: #5b6af5; }
</style>
