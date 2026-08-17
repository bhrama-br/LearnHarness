"use server";

import { redirect } from "next/navigation";
import { revalidatePath } from "next/cache";
import { authenticateUser, clearSession, hashPassword, requireUser, setSession } from "@/lib/auth";
import { createUser, getUserByEmail, saveAgentConfig } from "@/lib/db";

function fieldValue(formData: FormData, key: string) {
  return String(formData.get(key) ?? "").trim();
}

function parseConfiguredFields(formData: FormData, flow: "booking" | "cancel") {
  const rowIds = String(formData.get(`${flow}_field_ids`) ?? "")
    .split(",")
    .map((value) => value.trim())
    .filter(Boolean);

  return rowIds.flatMap((rowId, index) => {
    const endpointKey = fieldValue(formData, `${flow}_${rowId}_endpoint_key`);
    const label = fieldValue(formData, `${flow}_${rowId}_label`) || endpointKey;
    const fieldType = fieldValue(formData, `${flow}_${rowId}_field_type`) || "text";
    const questionPtBr = fieldValue(formData, `${flow}_${rowId}_question_pt_br`);
    const questionPtPt = fieldValue(formData, `${flow}_${rowId}_question_pt_pt`) || questionPtBr;
    const questionEnUs = fieldValue(formData, `${flow}_${rowId}_question_en_us`) || questionPtBr;

    if (!endpointKey || !questionPtBr) {
      return [];
    }

    return [{
      flow,
      fieldKey: endpointKey,
      endpointKey,
      fieldType,
      label,
      questionPtBr,
      questionPtPt,
      questionEnUs,
      required: formData.get(`${flow}_${rowId}_required`) === "on",
      sortOrder: index + 1,
    }];
  });
}

const messageKeys = [
  "initial_message",
  "confirmation_message",
  "end_call_message",
  "ask_time_message",
  "no_slots_message",
  "cancel_missing_message",
  "cancel_success_message",
  "repeat_code_message",
  "no_code_to_repeat_message",
  "error_message",
] as const;

function parseMessages(formData: FormData) {
  return Object.fromEntries(
    messageKeys.flatMap((messageKey) => [
      [`${messageKey}_pt_br`, fieldValue(formData, `${messageKey}_pt_br`)],
      [`${messageKey}_pt_pt`, fieldValue(formData, `${messageKey}_pt_pt`)],
      [`${messageKey}_en_us`, fieldValue(formData, `${messageKey}_en_us`)],
    ]),
  ) as Record<string, string>;
}

export async function registerAction(formData: FormData) {
  const name = fieldValue(formData, "name");
  const email = fieldValue(formData, "email").toLowerCase();
  const password = fieldValue(formData, "password");

  if (!name || !email || password.length < 6) {
    redirect("/register?error=invalid");
  }

  if (getUserByEmail(email)) {
    redirect("/register?error=exists");
  }

  const userId = createUser(name, email, hashPassword(password));
  await setSession(userId);
  redirect("/dashboard");
}

export async function loginAction(formData: FormData) {
  const email = fieldValue(formData, "email").toLowerCase();
  const password = fieldValue(formData, "password");
  const user = authenticateUser(email, password);

  if (!user) {
    redirect("/login?error=invalid");
  }

  await setSession(user.id);
  redirect("/dashboard");
}

export async function logoutAction() {
  await clearSession();
  redirect("/login");
}

export async function saveAgentAction(formData: FormData) {
  const user = await requireUser();
  const fields = [
    ...parseConfiguredFields(formData, "booking"),
    ...parseConfiguredFields(formData, "cancel"),
  ];

  saveAgentConfig({
    userId: user.id,
    name: fieldValue(formData, "name") || "Agente de reservas",
    businessName: fieldValue(formData, "business_name") || "Negocio",
    niche: fieldValue(formData, "niche") || "restaurant",
    reservationSubject: fieldValue(formData, "reservation_subject") || "reserva",
    language: fieldValue(formData, "language") || "pt_br",
    initialMessage: fieldValue(formData, "initial_message_pt_br") || "Ola. Posso marcar ou cancelar uma reserva. O que deseja fazer?",
    confirmationMessage: fieldValue(formData, "confirmation_message_pt_br") || "Reserva confirmada para {date} as {time}.",
    endCallMessage: fieldValue(formData, "end_call_message_pt_br") || "Vou desligar. Caso queira fazer a reserva, ligue novamente.",
    messages: parseMessages(formData),
    fields,
    endpoints: {
      availabilityUrl: fieldValue(formData, "availability_url"),
      availabilityDateParam: fieldValue(formData, "availability_date_param") || "date",
      availabilityPartySizeParam: fieldValue(formData, "availability_party_size_param") || "partySize",
      createReservationUrl: fieldValue(formData, "create_reservation_url"),
      cancelReservationUrl: fieldValue(formData, "cancel_reservation_url"),
      authHeaderName: fieldValue(formData, "auth_header_name"),
      authHeaderValue: fieldValue(formData, "auth_header_value"),
    },
  });

  revalidatePath("/dashboard");
  redirect("/dashboard?saved=1");
}
