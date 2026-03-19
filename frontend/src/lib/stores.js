import { writable } from "svelte/store";

export const route = writable({ page: "home", params: {} });

export function navigate(page, params = {}) {
  route.set({ page, params });
  // reflect in URL hash for shareability / back-button
  const hash = buildHash(page, params);
  window.location.hash = hash;
}

function buildHash(page, params) {
  if (page === "home") return "#/";
  if (page === "player") return `#/game/${params.code}/play`;
  if (page === "admin") return `#/game/${params.code}/admin?token=${params.token}`;
  if (page === "results") return `#/game/${params.code}/results`;
  return "#/";
}

export function parseHash() {
  const hash = window.location.hash.replace("#", "") || "/";
  const [path, qs] = hash.split("?");
  const parts = path.split("/").filter(Boolean);
  const query = Object.fromEntries(new URLSearchParams(qs || ""));

  if (parts[0] === "game" && parts[1] && parts[2] === "play") {
    return { page: "player", params: { code: parts[1] } };
  }
  if (parts[0] === "game" && parts[1] && parts[2] === "admin") {
    return { page: "admin", params: { code: parts[1], token: query.token || "" } };
  }
  if (parts[0] === "game" && parts[1] && parts[2] === "results") {
    return { page: "results", params: { code: parts[1] } };
  }
  return { page: "home", params: {} };
}
