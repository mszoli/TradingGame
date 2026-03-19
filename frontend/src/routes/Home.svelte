<script>
  import { navigate } from "../lib/stores.js";

  // --- Create game ---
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

  // --- Join game ---
  let joinCode = "";
  let joinName = "";
  let joinError = "";

  function joinGame() {
    joinError = "";
    const code = joinCode.trim().toUpperCase();
    const name = joinName.trim();
    if (!code || code.length !== 6) { joinError = "Enter a valid 6-character game code."; return; }
    if (!name) { joinError = "Enter your name."; return; }
    // Store name in sessionStorage so the player screen can use it
    sessionStorage.setItem(`player_name_${code}`, name);
    navigate("player", { code });
  }
</script>

<div class="page">
  <header>
    <div class="logo">📈 Trading Game</div>
    <p class="tagline">A real-time classroom trading simulation</p>
  </header>

  <div class="cards">
    <!-- JOIN CARD -->
    <div class="card">
      <h2>Join a Game</h2>
      <p class="sub">Got a code from your teacher? Enter it below.</p>

      <label for="join-code">Game Code</label>
      <input
        id="join-code"
        type="text"
        placeholder="ABC123"
        maxlength="6"
        bind:value={joinCode}
        on:input={() => (joinCode = joinCode.toUpperCase())}
      />

      <label for="join-name">Your Name</label>
      <input id="join-name" type="text" placeholder="e.g. Alice" maxlength="32" bind:value={joinName} />

      {#if joinError}<p class="error">{joinError}</p>{/if}

      <button class="btn primary" on:click={joinGame}>Join →</button>
    </div>

    <!-- CREATE CARD -->
    <div class="card">
      <h2>Create a Game</h2>
      <p class="sub">Set up a new session for your classroom.</p>

      <label for="num-rounds">Number of Rounds</label>
      <input id="num-rounds" type="number" min="1" max="50" bind:value={numRounds} />

      {#if createError}<p class="error">{createError}</p>{/if}

      {#if !createdGame}
        <button class="btn secondary" on:click={createGame} disabled={creating}>
          {creating ? "Creating…" : "Create Game"}
        </button>
      {:else}
        <div class="created-box">
          <div class="game-code">{createdGame.code}</div>
          <p class="created-label">Share this code with players</p>
          <img class="qr" src={createdGame.qr_url} alt="QR code" />
          <p class="created-label">or scan QR code</p>
          <button class="btn primary" on:click={goToAdmin}>Open Admin Panel →</button>
        </div>
      {/if}
    </div>
  </div>
</div>

<style>
  .page {
    min-height: 100vh;
    display: flex;
    flex-direction: column;
    align-items: center;
    padding: 48px 16px;
  }

  header {
    text-align: center;
    margin-bottom: 48px;
  }

  .logo {
    font-size: 2rem;
    font-weight: 800;
    letter-spacing: -0.5px;
  }

  .tagline {
    color: #888;
    margin-top: 6px;
  }

  .cards {
    display: flex;
    gap: 24px;
    flex-wrap: wrap;
    justify-content: center;
    width: 100%;
    max-width: 840px;
  }

  .card {
    background: #1a1a24;
    border: 1px solid #2a2a38;
    border-radius: 16px;
    padding: 32px;
    flex: 1;
    min-width: 280px;
    max-width: 380px;
    display: flex;
    flex-direction: column;
    gap: 12px;
  }

  h2 {
    font-size: 1.3rem;
    font-weight: 700;
  }

  .sub {
    color: #888;
    font-size: 0.9rem;
    margin-bottom: 4px;
  }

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

  input:focus {
    border-color: #5b6af5;
  }

  .btn {
    border: none;
    border-radius: 10px;
    cursor: pointer;
    font-family: inherit;
    font-size: 1rem;
    font-weight: 600;
    padding: 12px 20px;
    transition: opacity 0.15s, transform 0.1s;
    margin-top: 4px;
  }

  .btn:active { transform: scale(0.97); }
  .btn:disabled { opacity: 0.5; cursor: not-allowed; }

  .btn.primary {
    background: #5b6af5;
    color: #fff;
  }

  .btn.secondary {
    background: #2a2a38;
    color: #f0f0f5;
  }

  .error {
    color: #f87171;
    font-size: 0.85rem;
  }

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

  .created-label {
    color: #888;
    font-size: 0.85rem;
  }

  .qr {
    width: 160px;
    height: 160px;
    border-radius: 8px;
    background: #fff;
    padding: 6px;
  }
</style>
