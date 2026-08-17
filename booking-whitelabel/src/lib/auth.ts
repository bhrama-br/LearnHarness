import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import crypto from "crypto";
import { createSession, deleteSession, getUserByEmail, getUserBySession, type User } from "@/lib/db";

const SESSION_COOKIE = "booking_whitelabel_session";
const SESSION_DAYS = 7;

function hashPasswordWithSalt(password: string, salt: string) {
  return crypto.scryptSync(password, salt, 64).toString("hex");
}

export function hashPassword(password: string) {
  const salt = crypto.randomBytes(16).toString("hex");
  return `${salt}:${hashPasswordWithSalt(password, salt)}`;
}

export function verifyPassword(password: string, storedHash: string) {
  const [salt, hash] = storedHash.split(":");

  if (!salt || !hash) {
    return false;
  }

  const candidate = hashPasswordWithSalt(password, salt);
  return crypto.timingSafeEqual(Buffer.from(candidate, "hex"), Buffer.from(hash, "hex"));
}

export async function setSession(userId: number) {
  const sessionId = crypto.randomBytes(32).toString("hex");
  const expiresAt = new Date(Date.now() + SESSION_DAYS * 24 * 60 * 60 * 1000);
  createSession(sessionId, userId, expiresAt);

  const cookieStore = await cookies();
  cookieStore.set(SESSION_COOKIE, sessionId, {
    httpOnly: true,
    sameSite: "lax",
    secure: process.env.NODE_ENV === "production",
    path: "/",
    expires: expiresAt,
  });
}

export async function clearSession() {
  const cookieStore = await cookies();
  const sessionId = cookieStore.get(SESSION_COOKIE)?.value;

  if (sessionId) {
    deleteSession(sessionId);
  }

  cookieStore.delete(SESSION_COOKIE);
}

export async function getCurrentUser() {
  const cookieStore = await cookies();
  const sessionId = cookieStore.get(SESSION_COOKIE)?.value;

  if (!sessionId) {
    return null;
  }

  return getUserBySession(sessionId) ?? null;
}

export async function requireUser(): Promise<User> {
  const user = await getCurrentUser();

  if (!user) {
    redirect("/login");
  }

  return user;
}

export function authenticateUser(email: string, password: string) {
  const user = getUserByEmail(email);

  if (!user || !verifyPassword(password, user.password_hash)) {
    return null;
  }

  return user;
}
