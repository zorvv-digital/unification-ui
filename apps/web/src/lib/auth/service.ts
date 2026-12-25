import { localLogin } from "./local";
import { supabaseLogin, supabaseSettings } from "./supabase";
import type { LoginService } from "./types";

const { url, key } = supabaseSettings;

/** The real login when its settings are there, otherwise the test login. */
export const login: LoginService = url && key ? supabaseLogin(url, key) : localLogin;
