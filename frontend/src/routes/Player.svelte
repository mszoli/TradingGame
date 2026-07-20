<script>
  import { onMount, onDestroy } from "svelte";
  import socket from "../lib/socket.js";
  import { navigate } from "../lib/stores.js";

  export let code;

  let playerName = "";
  let state = null;        // game_state from server
  let error = "";
  let connected = false;
  let joining = false;
  let nameInput = "";
  let nameError = "";
  let kicked = false;

  // Persistent per-browser identity for this game, so a reconnect (flaky
  // wifi, dropped tab, phone locking the screen) always reclaims the same
  // slot instead of being treated as a name collision. Stored in
  // localStorage (survives tab close/reopen), unlike the old sessionStorage
  // approach which only survived within the same tab.
  function randomId() {
    // crypto.randomUUID() only exists in secure contexts (HTTPS/localhost).
    // This server is often reached over plain http://<lan-ip>:8000 in a
    // classroom, so fall back to a Math.random-based id — uniqueness, not
    // cryptographic strength, is all that's needed here.
    if (crypto?.randomUUID) return crypto.randomUUID();
    return "xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx".replace(/[xy]/g, (c) => {
      const r = (Math.random() * 16) | 0;
      const v = c === "x" ? r : (r & 0x3) | 0x8;
      return v.toString(16);
    });
  }

  function getClientId() {
    const key = `player_client_id_${code}`;
    let id = localStorage.getItem(key);
    if (!id) {
      id = randomId();
      localStorage.setItem(key, id);
    }
    return id;
  }

  // Restore name from localStorage (set by Home page when code was scanned)
  onMount(() => {
    const stored = localStorage.getItem(`player_name_${code}`);
    if (stored) {
      playerName = stored;
      connect();
    }

    socket.on("connect", () => { connected = true; if (playerName && !kicked) rejoin(); });
    socket.on("disconnect", () => { connected = false; });
    socket.on("joined", (data) => { joining = false; playerName = data.player_name; });
    socket.on("game_state", (data) => { state = data; error = ""; });
    socket.on("error", (data) => { error = data.message; joining = false; });
    socket.on("kicked", () => {
      kicked = true;
      joining = false;
      playerName = "";
      localStorage.removeItem(`player_name_${code}`);
    });

    return () => socket.off("connect").off("disconnect").off("joined").off("game_state").off("error").off("kicked");
  });

  onDestroy(() => {
    socket.disconnect();
  });

  function connect() {
    if (!socket.connected) socket.connect();
    else rejoin();
  }

  function rejoin() {
    if (playerName) {
      socket.emit("join_game", { game_code: code, player_name: playerName, client_id: getClientId() });
    }
  }

  function submitName() {
    nameError = "";
    const name = nameInput.trim();
    if (!name) { nameError = "Please enter your name."; return; }
    if (name.length > 32) { nameError = "Name too long."; return; }
    playerName = name;
    localStorage.setItem(`player_name_${code}`, name);
    joining = true;
    connect();
  }

  function act(action) {
    if (!state || state.has_acted || state.status !== "active") return;
    socket.emit("player_action", { action });
  }

  const ACTION_LABELS = {
    1:  { label: "BUY", sub: "1 share of Stock 1", color: "#3b82f6" },
    2:  { label: "BUY", sub: "1 share of Stock 2", color: "#10b981" },
    "-1": { label: "SELL ALL", sub: "Stock 1", color: "#f59e0b" },
    "-2": { label: "SELL ALL", sub: "Stock 2", color: "#ef4444" },
    0:  { label: "PASS", sub: "Do nothing", color: "#6b7280" },
  };
</script>

<div class="page">
  <!-- KICKED -->
  {#if kicked}
    <div class="center-card">
      <div class="logo">🚪</div>
      <h1>Removed</h1>
      <p class="sub">The host removed you from this game.</p>
      <button class="btn secondary" on:click={() => { kicked = false; navigate("home"); }}>
        Back to Home
      </button>
    </div>

  <!-- NAME ENTRY -->
  {:else if !playerName}
    <div class="center-card">
      <div class="logo">📈</div>
      <h1>Join Game</h1>
      <p class="code-display">{code}</p>

      <input
        type="text"
        placeholder="Your name"
        maxlength="32"
        bind:value={nameInput}
        on:keydown={(e) => e.key === "Enter" && submitName()}
        autofocus
      />
      {#if nameError}<p class="error">{nameError}</p>{/if}
      <button class="btn primary" on:click={submitName} disabled={joining}>
        {joining ? "Connecting…" : "Join →"}
      </button>
    </div>

  <!-- WAITING FOR GAME TO START -->
  {:else if !state || state.status === "waiting"}
    <div class="waiting-screen">
      <div class="ticker-wrap">
        <div class="ticker">
          📈 AAPL +2.4% &nbsp;|&nbsp; 💹 TSLA -1.1% &nbsp;|&nbsp; 🚀 GME +420% &nbsp;|&nbsp;
          📉 CRYPTO -99% &nbsp;|&nbsp; 💰 BUY HIGH SELL LOW &nbsp;|&nbsp; 🤑 TO THE MOON &nbsp;|&nbsp;
          📈 AAPL +2.4% &nbsp;|&nbsp; 💹 TSLA -1.1% &nbsp;|&nbsp; 🚀 GME +420% &nbsp;|&nbsp;
          📉 CRYPTO -99% &nbsp;|&nbsp; 💰 BUY HIGH SELL LOW &nbsp;|&nbsp; 🤑 TO THE MOON
        </div>
      </div>

      <div class="traders">
        <div class="trader" style="--delay: 0s">
          <div class="trader-body">🧑‍💼</div>
          <div class="speech-bubble">SELL! SELL!</div>
        </div>
        <div class="trader" style="--delay: 0.4s">
          <div class="trader-body">👩‍💻</div>
          <div class="speech-bubble">HODL!!!</div>
        </div>
        <div class="trader" style="--delay: 0.8s">
          <div class="trader-body">🧑‍🔬</div>
          <div class="speech-bubble">BUY THE DIP</div>
        </div>
        <div class="trader" style="--delay: 1.2s">
          <div class="trader-body">🤵</div>
          <div class="speech-bubble">IT'S FINE 🔥</div>
        </div>
      </div>

      <div class="wait-card">
        <div class="pulse-dot"></div>
        <h2>Waiting for game to start…</h2>
        <p class="name-badge">{playerName}</p>
        <p class="wait-tip">💡 Tip: Buy low, sell high. You're welcome.</p>
        {#if !connected}<p class="warn">Reconnecting…</p>{/if}
      </div>
    </div>

  <!-- ACTIVE GAME -->
  {:else if state.status === "active"}
    <div class="game-screen">
      <!-- top bar -->
      <div class="topbar">
        <div class="topbar-item">
          <span class="label">Round</span>
          <span class="value">{state.round} / {state.num_rounds}</span>
        </div>
        <div class="topbar-item">
          <span class="label">Stock 1</span>
          <span class="value blue">{state.price1}</span>
        </div>
        <div class="topbar-item">
          <span class="label">Stock 2</span>
          <span class="value green">{state.price2}</span>
        </div>
      </div>

      <!-- portfolio -->
      <div class="portfolio">
        <div class="portfolio-row">
          <span class="label">Portfolio Value</span>
          <span class="big-value">{state.value}</span>
        </div>
        <div class="portfolio-sub">
          <span>Cash: <b>{state.cash}</b></span>
          <span>S1: <b>{state.stock1}</b></span>
          <span>S2: <b>{state.stock2}</b></span>
        </div>
      </div>

      <!-- actions -->
      {#if state.has_acted}
        <div class="acted-msg">
          <div class="check">✓</div>
          <p>Action submitted — waiting for round to end</p>
        </div>
      {:else}
        <div class="actions-grid">
          {#each state.actions as action}
            {@const meta = ACTION_LABELS[String(action.value)]}
            <button
              class="action-btn"
              style="--c: {meta?.color ?? '#888'}"
              on:click={() => act(action.value)}
            >
              <span class="action-label">{meta?.label ?? action.label}</span>
              <span class="action-sub">{meta?.sub ?? ""}</span>
            </button>
          {/each}
        </div>
      {/if}

      {#if error}<p class="error">{error}</p>{/if}
      {#if !connected}<p class="warn">Reconnecting…</p>{/if}
    </div>

  <!-- FINISHED -->
  {:else if state.status === "finished"}
    <div class="center-card">
      <div class="trophy">🏆</div>
      <h2>Game Over!</h2>
      <p class="big-value">{state.value}</p>
      <p class="label">Final Portfolio Value</p>
      <button class="btn secondary" on:click={() => navigate("results", { code })}>
        See Results →
      </button>
    </div>
  {/if}
</div>

<style>
  .page {
    min-height: 100vh;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    padding: 16px;
  }

  .center-card {
    background: #1a1a24;
    border: 1px solid #2a2a38;
    border-radius: 20px;
    padding: 36px 28px;
    width: 100%;
    max-width: 380px;
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 14px;
    text-align: center;
  }

  .logo { font-size: 2.5rem; }
  .trophy { font-size: 3rem; }

  h1 { font-size: 1.8rem; font-weight: 800; }
  h2 { font-size: 1.4rem; font-weight: 700; }

  .code-display {
    font-size: 1.5rem;
    font-weight: 800;
    letter-spacing: 6px;
    color: #5b6af5;
  }

  .sub { color: #888; font-size: 0.9rem; }

  input {
    width: 100%;
    background: #0f0f13;
    border: 1px solid #333;
    border-radius: 10px;
    color: #f0f0f5;
    font-size: 1.1rem;
    font-family: inherit;
    padding: 12px 16px;
    outline: none;
    text-align: center;
  }
  input:focus { border-color: #5b6af5; }

  .btn {
    width: 100%;
    border: none;
    border-radius: 12px;
    cursor: pointer;
    font-family: inherit;
    font-size: 1rem;
    font-weight: 600;
    padding: 14px;
    transition: opacity 0.15s, transform 0.1s;
  }
  .btn:active { transform: scale(0.97); }
  .btn:disabled { opacity: 0.5; cursor: not-allowed; }
  .btn.primary { background: #5b6af5; color: #fff; }
  .btn.secondary { background: #2a2a38; color: #f0f0f5; }

  .name-badge {
    background: #2a2a38;
    border-radius: 8px;
    padding: 6px 16px;
    font-weight: 600;
    font-size: 1.1rem;
  }

  .waiting-screen {
    width: 100%;
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 24px;
    overflow: hidden;
  }

  /* Ticker tape */
  .ticker-wrap {
    width: 100%;
    background: #5b6af5;
    padding: 8px 0;
    overflow: hidden;
    white-space: nowrap;
  }
  .ticker {
    display: inline-block;
    animation: ticker 18s linear infinite;
    font-size: 0.85rem;
    font-weight: 600;
    color: #fff;
    padding-left: 100%;
  }
  @keyframes ticker {
    0% { transform: translateX(0); }
    100% { transform: translateX(-50%); }
  }

  /* Traders row */
  .traders {
    display: flex;
    gap: 20px;
    justify-content: center;
    flex-wrap: wrap;
  }

  .trader {
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 6px;
    animation: bounce 0.7s ease-in-out infinite alternate;
    animation-delay: var(--delay);
  }

  .trader-body {
    font-size: 3rem;
    line-height: 1;
  }

  .speech-bubble {
    background: #1a1a24;
    border: 1px solid #2a2a38;
    border-radius: 10px;
    padding: 4px 10px;
    font-size: 0.65rem;
    font-weight: 700;
    color: #f0f0f5;
    white-space: nowrap;
    position: relative;
  }
  .speech-bubble::before {
    content: "";
    position: absolute;
    top: -7px;
    left: 50%;
    transform: translateX(-50%);
    border: 4px solid transparent;
    border-bottom-color: #2a2a38;
  }

  @keyframes bounce {
    from { transform: translateY(0px); }
    to { transform: translateY(-10px); }
  }

  /* Wait card */
  .wait-card {
    background: #1a1a24;
    border: 1px solid #2a2a38;
    border-radius: 20px;
    padding: 28px 24px;
    width: 100%;
    max-width: 360px;
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 12px;
    text-align: center;
  }

  .wait-tip {
    font-size: 0.8rem;
    color: #666;
    font-style: italic;
  }

  .pulse-dot {
    width: 16px;
    height: 16px;
    border-radius: 50%;
    background: #5b6af5;
    animation: pulse 1.5s ease-in-out infinite;
  }
  @keyframes pulse {
    0%, 100% { transform: scale(1); opacity: 1; }
    50% { transform: scale(1.4); opacity: 0.6; }
  }

  /* game screen */
  .game-screen {
    width: 100%;
    max-width: 420px;
    display: flex;
    flex-direction: column;
    gap: 16px;
    padding-top: 8px;
  }

  .topbar {
    display: flex;
    gap: 8px;
  }

  .topbar-item {
    flex: 1;
    background: #1a1a24;
    border: 1px solid #2a2a38;
    border-radius: 12px;
    padding: 10px 8px;
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 2px;
  }

  .label {
    font-size: 0.7rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.5px;
    color: #888;
  }

  .value {
    font-size: 1rem;
    font-weight: 700;
  }
  .value.blue { color: #3b82f6; }
  .value.green { color: #10b981; }

  .portfolio {
    background: #1a1a24;
    border: 1px solid #2a2a38;
    border-radius: 16px;
    padding: 20px;
    display: flex;
    flex-direction: column;
    gap: 8px;
  }

  .portfolio-row {
    display: flex;
    justify-content: space-between;
    align-items: center;
  }

  .big-value {
    font-size: 1.8rem;
    font-weight: 800;
  }

  .portfolio-sub {
    display: flex;
    gap: 16px;
    font-size: 0.85rem;
    color: #aaa;
  }

  .actions-grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 10px;
  }

  .action-btn {
    background: color-mix(in srgb, var(--c) 15%, #1a1a24);
    border: 1.5px solid var(--c);
    border-radius: 14px;
    color: #f0f0f5;
    cursor: pointer;
    font-family: inherit;
    padding: 18px 10px;
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 4px;
    transition: background 0.15s, transform 0.1s;
  }

  .action-btn:active { transform: scale(0.95); }

  .action-label {
    font-size: 0.95rem;
    font-weight: 700;
    color: var(--c);
  }

  .action-sub {
    font-size: 0.75rem;
    color: #aaa;
    text-align: center;
  }

  /* PASS button spans full width */
  .action-btn:last-child:nth-child(odd) {
    grid-column: 1 / -1;
  }

  .acted-msg {
    background: #1a1a24;
    border: 1px solid #2a2a38;
    border-radius: 16px;
    padding: 32px 20px;
    text-align: center;
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 10px;
  }

  .check {
    font-size: 2.5rem;
    color: #10b981;
  }

  .error { color: #f87171; font-size: 0.85rem; text-align: center; }
  .warn { color: #f59e0b; font-size: 0.8rem; text-align: center; }
</style>
