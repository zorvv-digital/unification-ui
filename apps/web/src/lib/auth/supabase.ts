import { createBrowserClient } from "@supabase/ssr";
import type { AuthError, SupabaseClient } from "@supabase/supabase-js";

import { ApiError } from "@/lib/api/error";

import type { LoginService } from "./types";

export const supabaseSettings = {
  url: process.env.NEXT_PUBLIC_SUPABASE_URL,
  key: process.env.NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY,
};

const EMAIL_TAKEN = "This email already has an account. Log in.";
const LINK_INVALID = "This link is no longer valid. Send a new link.";

function check(error: AuthError | null) {
  if (!error) return;
  const status = error.status ?? 0;
  if (status === 0) throw ApiError.wrap(error);
  switch (error.code) {
    case "invalid_credentials":
      throw new ApiError(401, "wrong_login", "Email or password is incorrect.");
    case "user_already_exists":
    case "email_exists":
      throw new ApiError(409, "email_taken", EMAIL_TAKEN);
    case "weak_password": {
      const message = "Use at least 8 characters.";
      throw new ApiError(422, "validation_error", message, { password: message });
    }
    case "session_not_found":
    case "otp_expired":
      throw new ApiError(410, "link_invalid", LINK_INVALID);
    case "over_email_send_rate_limit":
    case "over_request_rate_limit":
      throw new ApiError(429, "too_many", "Too many tries. Wait a minute and try again.");
    default:
      throw new ApiError(status, error.code ?? "login_error", error.message);
  }
}

/**
 * Login with Supabase. It keeps the session in cookies, renews it by itself, and reads the login
 * from the address when the person comes back from Google or from an email.
 */
export function supabaseLogin(
  url: string,
  key: string,
  { auth }: Pick<SupabaseClient, "auth"> = createBrowserClient(url, key),
): LoginService {
  const address = (path: string) => new URL(path, window.location.origin).toString();

  async function session() {
    return (await auth.getSession()).data.session;
  }

  return {
    async getAccessToken() {
      if (typeof window === "undefined") return null;
      return (await session())?.access_token ?? null;
    },
    async signUp({ name, email, password }) {
      const { data, error } = await auth.signUp({
        email,
        password,
        options: { data: { full_name: name }, emailRedirectTo: address("/") },
      });
      check(error);
      // Supabase doesn't say that an email is taken: it answers with a user without identities.
      if (data.user?.identities?.length === 0) throw new ApiError(409, "email_taken", EMAIL_TAKEN);
    },
    async logIn({ email, password }) {
      check((await auth.signInWithPassword({ email, password })).error);
    },
    async continueWithGoogle(returnTo) {
      const options = { redirectTo: address(returnTo) };
      check((await auth.signInWithOAuth({ provider: "google", options })).error);
    },
    async sendResetEmail(email) {
      const redirectTo = address("/reset-password");
      check((await auth.resetPasswordForEmail(email, { redirectTo })).error);
    },
    async setNewPassword(password) {
      // An expired or used link brings no session.
      if (!(await session())) throw new ApiError(410, "link_invalid", LINK_INVALID);
      check((await auth.updateUser({ password })).error);
    },
    async resendVerification() {
      const email = (await session())?.user.email;
      if (email) check((await auth.resend({ type: "signup", email })).error);
    },
    async logOut() {
      check((await auth.signOut({ scope: "local" })).error);
    },
  };
}
