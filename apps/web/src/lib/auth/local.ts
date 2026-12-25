import { ApiError } from "@/lib/api/error";
import { API_URL } from "@/lib/env";

import type { LoginService } from "./types";

const TOKEN = "local_login";

/** The link in a test email comes back with the login in the address. */
function takeTokenFromAddress() {
  const token = new URLSearchParams(window.location.hash.slice(1)).get(TOKEN);
  if (!token) return;
  localStorage.setItem(TOKEN, token);
  window.history.replaceState(null, "", window.location.pathname + window.location.search);
}

async function getAccessToken() {
  if (typeof window === "undefined") return null;
  takeTokenFromAddress();
  return localStorage.getItem(TOKEN);
}

async function post(path: string, body: object, token?: string | null) {
  const response = await fetch(`${API_URL}/api/v1/local-login/${path}`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
    body: JSON.stringify(body),
  });
  if (!response.ok) throw await ApiError.from(response);
  return response;
}

async function start(path: string, body: object) {
  const { access_token } = await (await post(path, body)).json();
  localStorage.setItem(TOKEN, access_token);
}

/** Test login of a developer's own backend. Same behaviour as the real one, no account needed. */
export const localLogin: LoginService = {
  getAccessToken,
  signUp: (input) => start("sign-up", input),
  logIn: (input) => start("log-in", input),
  async continueWithGoogle(returnTo) {
    const email = window.prompt("Test login. Which Google account?", "omar@example.com");
    if (!email) return;
    await start("google", { email });
    window.location.assign(returnTo);
  },
  async sendResetEmail(email) {
    await post("reset-email", { email });
  },
  async setNewPassword(password) {
    const token = new URLSearchParams(window.location.search).get("token") ?? "";
    await start("reset-password", { token, password });
  },
  async resendVerification() {
    await post("resend-verification", {}, await getAccessToken());
  },
  async logOut() {
    localStorage.removeItem(TOKEN);
  },
};
