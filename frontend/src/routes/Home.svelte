<script>
  import { navigate } from "../lib/stores.js";

  let joinCode = "";
  let joinName = "";
  let joinError = "";

  function joinGame() {
    joinError = "";
    const code = joinCode.trim().toUpperCase();
    const name = joinName.trim();
    if (!code || code.length !== 6) { joinError = "Enter a valid 6-character game code."; return; }
    if (!name) { joinError = "Enter your name."; return; }
    sessionStorage.setItem(`player_name_${code}`, name);
    navigate("player", { code });
  }
</script>

<div class="page">
  <header>
    <div class="logo">📈 Trading Game</div>
    <p class="tagline">A real-time classroom trading simulation</p>
  </header>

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
    <input id="join-name" type="text" placeholder="e.g. Alice" maxlength="32" bind:value={joinName}
      on:keydown={(e) => e.key === "Enter" && joinGame()}
    />

    {#if joinError}<p class="error">{joinError}</p>{/if}

    <button class="btn primary" on:click={joinGame}>Join →</button>
  </div>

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

  header { text-align: center; }

  .logo { font-size: 2rem; font-weight: 800; letter-spacing: -0.5px; }
  .tagline { color: #888; margin-top: 6px; }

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
  .btn.primary { background: #5b6af5; color: #fff; }

  .error { color: #f87171; font-size: 0.85rem; }

</style>
