"use client";

import { useAction } from "@/lib/api/query";

import { login } from "./service";

const ME = ["/api/v1/me"];

export const useSignUp = () => useAction(login.signUp, ME);
export const useLogIn = () => useAction(login.logIn, ME);
export const useContinueWithGoogle = () => useAction(login.continueWithGoogle);
export const useSendResetEmail = () => useAction(login.sendResetEmail);
export const useSetNewPassword = () => useAction(login.setNewPassword, ME);
export const useResendVerification = () => useAction(login.resendVerification);
export const useLogOut = () => useAction(login.logOut, ME);
