import { ApiError } from "@/lib/api/error";

export type SignUp = { name: string; email: string; password: string };
export type LogIn = { email: string; password: string };

/**
 * Everything the login screens need. The screens don't know which login is behind it.
 * Failed calls throw an `ApiError` whose `message` is shown to the person.
 */
export interface LoginService {
  /** The token for the backend; `null` = not logged in. */
  getAccessToken(): Promise<string | null>;
  signUp(input: SignUp): Promise<void>;
  logIn(input: LogIn): Promise<void>;
  /** Leaves the page and comes back to `returnTo`, for example `/invite/abc`. */
  continueWithGoogle(returnTo: string): Promise<void>;
  /** Succeeds for an unknown email too, so nobody can find out who has an account. */
  sendResetEmail(email: string): Promise<void>;
  /** On `/reset-password`, opened from the email. */
  setNewPassword(password: string): Promise<void>;
  resendVerification(): Promise<void>;
  /** Ends the login on this device only. */
  logOut(): Promise<void>;
}

/**
 * Example login until the real one is built: everything works, nothing is checked.
 * The password "wrong" shows the error for a wrong password, "taken@example.com" the one for an
 * email that already has an account.
 */
const exampleLogin: LoginService = {
  getAccessToken: async () => null,
  async signUp({ email, password }) {
    if (password.length < 8) {
      const message = "Use at least 8 characters.";
      throw new ApiError(422, "validation_error", message, { password: message });
    }
    if (email === "taken@example.com")
      throw new ApiError(409, "email_taken", "This email already has an account. Log in.");
  },
  async logIn({ password }) {
    if (password === "wrong")
      throw new ApiError(401, "wrong_login", "Email or password is incorrect.");
  },
  async continueWithGoogle(returnTo) {
    window.location.assign(returnTo);
  },
  async sendResetEmail() {},
  async setNewPassword() {},
  async resendVerification() {},
  async logOut() {},
};

export const login: LoginService = exampleLogin;
