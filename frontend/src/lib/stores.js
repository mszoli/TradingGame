import { writable } from "svelte/store";

export const route = writable({ page: "home", params: {} });

export function navigate(page, params = {}) {
  const url = buildPath(page, params);
  window.history.pushState({}, "", url);
  route.set({ page, params });
}

function buildPath(page, params) {
  if (page === "home") return "/";
  if (page === "admin") return `/game/${params.code}/admin?token=${params.token}`;
  if (page === "adminhome") return "/admin";
  if (page === "history") return "/history";
  if (page === "player") return `/game/${params.code}/play`;
  if (page === "results") return `/game/${params.code}/results`;
  return "/";
}

export function parsePath() {
  const path = window.location.pathname;
  const qs = window.location.search;
  const parts = path.split("/").filter(Boolean);
  const query = Object.fromEntries(new URLSearchParams(qs));

  if (parts[0] === "admin" && !parts[1]) {
    return { page: "adminhome", params: {} };
  }
  if (parts[0] === "history") {
    return { page: "history", params: {} };
  }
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
