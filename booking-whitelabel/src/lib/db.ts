import Database from "better-sqlite3";
import fs from "fs";
import path from "path";

const projectRoot = process.cwd().endsWith("booking-whitelabel")
  ? process.cwd()
  : path.join(process.cwd(), "booking-whitelabel");
const dataDir = path.dirname(process.env.DATABASE_PATH ?? path.join(projectRoot, "data", "whitelabel.sqlite"));

fs.mkdirSync(dataDir, { recursive: true });

const dbPath = process.env.DATABASE_PATH ?? path.join(dataDir, "whitelabel.sqlite");
const db = new Database(dbPath);

db.pragma("journal_mode = WAL");
db.pragma("foreign_keys = ON");

db.exec(`
  CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
  );

  CREATE TABLE IF NOT EXISTS sessions (
    id TEXT PRIMARY KEY,
    user_id INTEGER NOT NULL,
    expires_at TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
  );

  CREATE TABLE IF NOT EXISTS agents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    business_name TEXT NOT NULL,
    niche TEXT NOT NULL,
    reservation_subject TEXT NOT NULL,
    language TEXT NOT NULL DEFAULT 'pt_br',
    initial_message TEXT NOT NULL,
    confirmation_message TEXT NOT NULL,
    end_call_message TEXT NOT NULL,
    initial_message_pt_br TEXT NOT NULL DEFAULT '',
    initial_message_pt_pt TEXT NOT NULL DEFAULT '',
    initial_message_en_us TEXT NOT NULL DEFAULT '',
    confirmation_message_pt_br TEXT NOT NULL DEFAULT '',
    confirmation_message_pt_pt TEXT NOT NULL DEFAULT '',
    confirmation_message_en_us TEXT NOT NULL DEFAULT '',
    end_call_message_pt_br TEXT NOT NULL DEFAULT '',
    end_call_message_pt_pt TEXT NOT NULL DEFAULT '',
    end_call_message_en_us TEXT NOT NULL DEFAULT '',
    ask_time_message_pt_br TEXT NOT NULL DEFAULT '',
    ask_time_message_pt_pt TEXT NOT NULL DEFAULT '',
    ask_time_message_en_us TEXT NOT NULL DEFAULT '',
    no_slots_message_pt_br TEXT NOT NULL DEFAULT '',
    no_slots_message_pt_pt TEXT NOT NULL DEFAULT '',
    no_slots_message_en_us TEXT NOT NULL DEFAULT '',
    cancel_missing_message_pt_br TEXT NOT NULL DEFAULT '',
    cancel_missing_message_pt_pt TEXT NOT NULL DEFAULT '',
    cancel_missing_message_en_us TEXT NOT NULL DEFAULT '',
    cancel_success_message_pt_br TEXT NOT NULL DEFAULT '',
    cancel_success_message_pt_pt TEXT NOT NULL DEFAULT '',
    cancel_success_message_en_us TEXT NOT NULL DEFAULT '',
    repeat_code_message_pt_br TEXT NOT NULL DEFAULT '',
    repeat_code_message_pt_pt TEXT NOT NULL DEFAULT '',
    repeat_code_message_en_us TEXT NOT NULL DEFAULT '',
    no_code_to_repeat_message_pt_br TEXT NOT NULL DEFAULT '',
    no_code_to_repeat_message_pt_pt TEXT NOT NULL DEFAULT '',
    no_code_to_repeat_message_en_us TEXT NOT NULL DEFAULT '',
    error_message_pt_br TEXT NOT NULL DEFAULT '',
    error_message_pt_pt TEXT NOT NULL DEFAULT '',
    error_message_en_us TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
  );

  CREATE TABLE IF NOT EXISTS agent_fields (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    agent_id INTEGER NOT NULL,
    flow TEXT NOT NULL DEFAULT 'booking',
    field_key TEXT NOT NULL,
    endpoint_key TEXT NOT NULL DEFAULT '',
    field_type TEXT NOT NULL DEFAULT 'text',
    label TEXT NOT NULL,
    question TEXT NOT NULL,
    question_pt_br TEXT NOT NULL DEFAULT '',
    question_pt_pt TEXT NOT NULL DEFAULT '',
    question_en_us TEXT NOT NULL DEFAULT '',
    required INTEGER NOT NULL DEFAULT 1,
    sort_order INTEGER NOT NULL,
    FOREIGN KEY (agent_id) REFERENCES agents(id) ON DELETE CASCADE,
    UNIQUE(agent_id, flow, endpoint_key)
  );

  CREATE TABLE IF NOT EXISTS agent_endpoints (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    agent_id INTEGER NOT NULL UNIQUE,
    availability_url TEXT NOT NULL,
    availability_date_param TEXT NOT NULL DEFAULT 'date',
    availability_party_size_param TEXT NOT NULL DEFAULT 'partySize',
    create_reservation_url TEXT NOT NULL,
    cancel_reservation_url TEXT NOT NULL,
    auth_header_name TEXT NOT NULL DEFAULT '',
    auth_header_value TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (agent_id) REFERENCES agents(id) ON DELETE CASCADE
  );
`);

const endpointColumns = db.prepare("PRAGMA table_info(agent_endpoints)").all() as { name: string }[];
const endpointColumnNames = new Set(endpointColumns.map((column) => column.name));

for (const [columnName, definition] of [
  ["availability_date_param", "TEXT NOT NULL DEFAULT 'date'"],
  ["availability_party_size_param", "TEXT NOT NULL DEFAULT 'partySize'"],
] as const) {
  if (!endpointColumnNames.has(columnName)) {
    db.prepare(`ALTER TABLE agent_endpoints ADD COLUMN ${columnName} ${definition}`).run();
  }
}

const agentColumns = db.prepare("PRAGMA table_info(agents)").all() as { name: string }[];
const agentColumnNames = new Set(agentColumns.map((column) => column.name));

for (const [columnName, definition] of [
  ["initial_message_pt_br", "TEXT NOT NULL DEFAULT ''"],
  ["initial_message_pt_pt", "TEXT NOT NULL DEFAULT ''"],
  ["initial_message_en_us", "TEXT NOT NULL DEFAULT ''"],
  ["confirmation_message_pt_br", "TEXT NOT NULL DEFAULT ''"],
  ["confirmation_message_pt_pt", "TEXT NOT NULL DEFAULT ''"],
  ["confirmation_message_en_us", "TEXT NOT NULL DEFAULT ''"],
  ["end_call_message_pt_br", "TEXT NOT NULL DEFAULT ''"],
  ["end_call_message_pt_pt", "TEXT NOT NULL DEFAULT ''"],
  ["end_call_message_en_us", "TEXT NOT NULL DEFAULT ''"],
  ["ask_time_message_pt_br", "TEXT NOT NULL DEFAULT ''"],
  ["ask_time_message_pt_pt", "TEXT NOT NULL DEFAULT ''"],
  ["ask_time_message_en_us", "TEXT NOT NULL DEFAULT ''"],
  ["no_slots_message_pt_br", "TEXT NOT NULL DEFAULT ''"],
  ["no_slots_message_pt_pt", "TEXT NOT NULL DEFAULT ''"],
  ["no_slots_message_en_us", "TEXT NOT NULL DEFAULT ''"],
  ["cancel_missing_message_pt_br", "TEXT NOT NULL DEFAULT ''"],
  ["cancel_missing_message_pt_pt", "TEXT NOT NULL DEFAULT ''"],
  ["cancel_missing_message_en_us", "TEXT NOT NULL DEFAULT ''"],
  ["cancel_success_message_pt_br", "TEXT NOT NULL DEFAULT ''"],
  ["cancel_success_message_pt_pt", "TEXT NOT NULL DEFAULT ''"],
  ["cancel_success_message_en_us", "TEXT NOT NULL DEFAULT ''"],
  ["repeat_code_message_pt_br", "TEXT NOT NULL DEFAULT ''"],
  ["repeat_code_message_pt_pt", "TEXT NOT NULL DEFAULT ''"],
  ["repeat_code_message_en_us", "TEXT NOT NULL DEFAULT ''"],
  ["no_code_to_repeat_message_pt_br", "TEXT NOT NULL DEFAULT ''"],
  ["no_code_to_repeat_message_pt_pt", "TEXT NOT NULL DEFAULT ''"],
  ["no_code_to_repeat_message_en_us", "TEXT NOT NULL DEFAULT ''"],
  ["error_message_pt_br", "TEXT NOT NULL DEFAULT ''"],
  ["error_message_pt_pt", "TEXT NOT NULL DEFAULT ''"],
  ["error_message_en_us", "TEXT NOT NULL DEFAULT ''"],
] as const) {
  if (!agentColumnNames.has(columnName)) {
    db.prepare(`ALTER TABLE agents ADD COLUMN ${columnName} ${definition}`).run();
  }
}

const agentFieldColumns = db.prepare("PRAGMA table_info(agent_fields)").all() as { name: string }[];
const agentFieldColumnNames = new Set(agentFieldColumns.map((column) => column.name));

for (const [columnName, definition] of [
  ["flow", "TEXT NOT NULL DEFAULT 'booking'"],
  ["endpoint_key", "TEXT NOT NULL DEFAULT ''"],
  ["field_type", "TEXT NOT NULL DEFAULT 'text'"],
  ["question_pt_br", "TEXT NOT NULL DEFAULT ''"],
  ["question_pt_pt", "TEXT NOT NULL DEFAULT ''"],
  ["question_en_us", "TEXT NOT NULL DEFAULT ''"],
] as const) {
  if (!agentFieldColumnNames.has(columnName)) {
    db.prepare(`ALTER TABLE agent_fields ADD COLUMN ${columnName} ${definition}`).run();
  }
}

db.prepare("UPDATE agent_fields SET flow = 'booking' WHERE flow = ''").run();
db.prepare("UPDATE agent_fields SET endpoint_key = field_key WHERE endpoint_key = ''").run();
db.prepare("UPDATE agent_fields SET question_pt_br = question WHERE question_pt_br = ''").run();
db.prepare("UPDATE agent_fields SET question_pt_pt = question WHERE question_pt_pt = ''").run();
db.prepare("UPDATE agent_fields SET question_en_us = question WHERE question_en_us = ''").run();
db.prepare(`
  UPDATE agent_fields
  SET field_type = CASE endpoint_key
    WHEN 'customer_name' THEN 'name'
    WHEN 'customer_phone' THEN 'phone'
    WHEN 'customer_email' THEN 'email'
    WHEN 'party_size' THEN 'party_size'
    WHEN 'reservation_date' THEN 'date'
    WHEN 'reservation_time' THEN 'time'
    WHEN 'reservation_code' THEN 'reservation_code'
    ELSE field_type
  END
  WHERE field_type = 'text'
`).run();

db.prepare("UPDATE agents SET initial_message_pt_br = initial_message WHERE initial_message_pt_br = ''").run();
db.prepare("UPDATE agents SET initial_message_pt_pt = initial_message WHERE initial_message_pt_pt = ''").run();
db.prepare("UPDATE agents SET initial_message_en_us = initial_message WHERE initial_message_en_us = ''").run();
db.prepare("UPDATE agents SET confirmation_message_pt_br = confirmation_message WHERE confirmation_message_pt_br = ''").run();
db.prepare("UPDATE agents SET confirmation_message_pt_pt = confirmation_message WHERE confirmation_message_pt_pt = ''").run();
db.prepare("UPDATE agents SET confirmation_message_en_us = confirmation_message WHERE confirmation_message_en_us = ''").run();
db.prepare("UPDATE agents SET end_call_message_pt_br = end_call_message WHERE end_call_message_pt_br = ''").run();
db.prepare("UPDATE agents SET end_call_message_pt_pt = end_call_message WHERE end_call_message_pt_pt = ''").run();
db.prepare("UPDATE agents SET end_call_message_en_us = end_call_message WHERE end_call_message_en_us = ''").run();
db.prepare("UPDATE agents SET ask_time_message_pt_br = 'Tenho estes horários disponíveis: {times}. Qual prefere?' WHERE ask_time_message_pt_br = ''").run();
db.prepare("UPDATE agents SET ask_time_message_pt_pt = 'Tenho estes horários disponíveis: {times}. Qual prefere?' WHERE ask_time_message_pt_pt = ''").run();
db.prepare("UPDATE agents SET ask_time_message_en_us = 'These times are available: {times}. Which one would you like?' WHERE ask_time_message_en_us = ''").run();
db.prepare("UPDATE agents SET no_slots_message_pt_br = 'Não encontrei horários disponíveis para essa data. Quer tentar outra data?' WHERE no_slots_message_pt_br = ''").run();
db.prepare("UPDATE agents SET no_slots_message_pt_pt = 'Não encontrei horários disponíveis para essa data. Quer tentar outra data?' WHERE no_slots_message_pt_pt = ''").run();
db.prepare("UPDATE agents SET no_slots_message_en_us = 'I could not find available times for that date. Would you like to try another date?' WHERE no_slots_message_en_us = ''").run();
db.prepare("UPDATE agents SET cancel_missing_message_pt_br = 'Para desmarcar, preciso dos dados de cancelamento configurados.' WHERE cancel_missing_message_pt_br = ''").run();
db.prepare("UPDATE agents SET cancel_missing_message_pt_pt = 'Para desmarcar, preciso dos dados de cancelamento configurados.' WHERE cancel_missing_message_pt_pt = ''").run();
db.prepare("UPDATE agents SET cancel_missing_message_en_us = 'To cancel, I need the configured cancellation details.' WHERE cancel_missing_message_en_us = ''").run();
db.prepare("UPDATE agents SET cancel_success_message_pt_br = 'Reserva desmarcada com sucesso.' WHERE cancel_success_message_pt_br = ''").run();
db.prepare("UPDATE agents SET cancel_success_message_pt_pt = 'Reserva desmarcada com sucesso.' WHERE cancel_success_message_pt_pt = ''").run();
db.prepare("UPDATE agents SET cancel_success_message_en_us = 'Reservation cancelled successfully.' WHERE cancel_success_message_en_us = ''").run();
db.prepare("UPDATE agents SET repeat_code_message_pt_br = 'Claro. O número da sua reserva é {code}.' WHERE repeat_code_message_pt_br = ''").run();
db.prepare("UPDATE agents SET repeat_code_message_pt_pt = 'Claro. O número da sua reserva é {code}.' WHERE repeat_code_message_pt_pt = ''").run();
db.prepare("UPDATE agents SET repeat_code_message_en_us = 'Sure. Your reservation number is {code}.' WHERE repeat_code_message_en_us = ''").run();
db.prepare("UPDATE agents SET no_code_to_repeat_message_pt_br = 'Ainda não tenho um número de reserva para repetir nesta chamada.' WHERE no_code_to_repeat_message_pt_br = ''").run();
db.prepare("UPDATE agents SET no_code_to_repeat_message_pt_pt = 'Ainda não tenho um número de reserva para repetir nesta chamada.' WHERE no_code_to_repeat_message_pt_pt = ''").run();
db.prepare("UPDATE agents SET no_code_to_repeat_message_en_us = 'I do not have a reservation number to repeat yet in this call.' WHERE no_code_to_repeat_message_en_us = ''").run();
db.prepare("UPDATE agents SET error_message_pt_br = '{message}' WHERE error_message_pt_br = ''").run();
db.prepare("UPDATE agents SET error_message_pt_pt = '{message}' WHERE error_message_pt_pt = ''").run();
db.prepare("UPDATE agents SET error_message_en_us = '{message}' WHERE error_message_en_us = ''").run();

export type User = {
  id: number;
  name: string;
  email: string;
  password_hash: string;
  created_at: string;
};

export type Agent = {
  id: number;
  user_id: number;
  name: string;
  business_name: string;
  niche: string;
  reservation_subject: string;
  language: string;
  initial_message: string;
  confirmation_message: string;
  end_call_message: string;
  initial_message_pt_br: string;
  initial_message_pt_pt: string;
  initial_message_en_us: string;
  confirmation_message_pt_br: string;
  confirmation_message_pt_pt: string;
  confirmation_message_en_us: string;
  end_call_message_pt_br: string;
  end_call_message_pt_pt: string;
  end_call_message_en_us: string;
  ask_time_message_pt_br: string;
  ask_time_message_pt_pt: string;
  ask_time_message_en_us: string;
  no_slots_message_pt_br: string;
  no_slots_message_pt_pt: string;
  no_slots_message_en_us: string;
  cancel_missing_message_pt_br: string;
  cancel_missing_message_pt_pt: string;
  cancel_missing_message_en_us: string;
  cancel_success_message_pt_br: string;
  cancel_success_message_pt_pt: string;
  cancel_success_message_en_us: string;
  repeat_code_message_pt_br: string;
  repeat_code_message_pt_pt: string;
  repeat_code_message_en_us: string;
  no_code_to_repeat_message_pt_br: string;
  no_code_to_repeat_message_pt_pt: string;
  no_code_to_repeat_message_en_us: string;
  error_message_pt_br: string;
  error_message_pt_pt: string;
  error_message_en_us: string;
  created_at: string;
  updated_at: string;
};

export type AgentField = {
  id: number;
  agent_id: number;
  flow: string;
  field_key: string;
  endpoint_key: string;
  field_type: string;
  label: string;
  question: string;
  question_pt_br: string;
  question_pt_pt: string;
  question_en_us: string;
  required: number;
  sort_order: number;
};

export type AgentEndpoints = {
  id: number;
  agent_id: number;
  availability_url: string;
  availability_date_param: string;
  availability_party_size_param: string;
  create_reservation_url: string;
  cancel_reservation_url: string;
  auth_header_name: string;
  auth_header_value: string;
  created_at: string;
  updated_at: string;
};

export type AgentConfig = {
  agent: Agent;
  fields: AgentField[];
  endpoints: AgentEndpoints | null;
};

export function createUser(name: string, email: string, passwordHash: string) {
  const result = db.prepare("INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)").run(name, email, passwordHash);
  return Number(result.lastInsertRowid);
}

export function getUserByEmail(email: string) {
  return db.prepare("SELECT * FROM users WHERE lower(email) = lower(?)").get(email) as User | undefined;
}

export function getUserBySession(sessionId: string) {
  return db.prepare(`
    SELECT users.*
    FROM sessions
    JOIN users ON users.id = sessions.user_id
    WHERE sessions.id = ? AND sessions.expires_at > datetime('now')
  `).get(sessionId) as User | undefined;
}

export function createSession(sessionId: string, userId: number, expiresAt: Date) {
  db.prepare("INSERT INTO sessions (id, user_id, expires_at) VALUES (?, ?, ?)").run(
    sessionId,
    userId,
    expiresAt.toISOString(),
  );
}

export function deleteSession(sessionId: string) {
  db.prepare("DELETE FROM sessions WHERE id = ?").run(sessionId);
}

export function getAgentConfigForUser(userId: number): AgentConfig | null {
  const agent = db.prepare("SELECT * FROM agents WHERE user_id = ? ORDER BY id LIMIT 1").get(userId) as Agent | undefined;

  if (!agent) {
    return null;
  }

  return getAgentConfig(agent.id);
}

export function getAgentConfig(agentId: number): AgentConfig | null {
  const agent = db.prepare("SELECT * FROM agents WHERE id = ?").get(agentId) as Agent | undefined;

  if (!agent) {
    return null;
  }

  const fields = db.prepare("SELECT * FROM agent_fields WHERE agent_id = ? ORDER BY sort_order").all(agentId) as AgentField[];
  const endpoints = db.prepare("SELECT * FROM agent_endpoints WHERE agent_id = ?").get(agentId) as AgentEndpoints | undefined;

  return {
    agent,
    fields,
    endpoints: endpoints ?? null,
  };
}

export type SaveAgentInput = {
  userId: number;
  name: string;
  businessName: string;
  niche: string;
  reservationSubject: string;
  language: string;
  initialMessage: string;
  confirmationMessage: string;
  endCallMessage: string;
  messages: Record<string, string>;
  fields: Array<{
    flow: string;
    fieldKey: string;
    endpointKey: string;
    fieldType: string;
    label: string;
    questionPtBr: string;
    questionPtPt: string;
    questionEnUs: string;
    required: boolean;
    sortOrder: number;
  }>;
  endpoints: {
    availabilityUrl: string;
    availabilityDateParam: string;
    availabilityPartySizeParam: string;
    createReservationUrl: string;
    cancelReservationUrl: string;
    authHeaderName: string;
    authHeaderValue: string;
  };
};

export function saveAgentConfig(input: SaveAgentInput) {
  const existing = db.prepare("SELECT id FROM agents WHERE user_id = ? ORDER BY id LIMIT 1").get(input.userId) as { id: number } | undefined;
  const transaction = db.transaction(() => {
    let agentId = existing?.id;

    if (agentId) {
      db.prepare(`
        UPDATE agents
        SET name = ?, business_name = ?, niche = ?, reservation_subject = ?, language = ?, initial_message = ?,
          confirmation_message = ?, end_call_message = ?, initial_message_pt_br = ?, initial_message_pt_pt = ?,
          initial_message_en_us = ?, confirmation_message_pt_br = ?, confirmation_message_pt_pt = ?,
          confirmation_message_en_us = ?, end_call_message_pt_br = ?, end_call_message_pt_pt = ?,
          end_call_message_en_us = ?, ask_time_message_pt_br = ?, ask_time_message_pt_pt = ?, ask_time_message_en_us = ?,
          no_slots_message_pt_br = ?, no_slots_message_pt_pt = ?, no_slots_message_en_us = ?,
          cancel_missing_message_pt_br = ?, cancel_missing_message_pt_pt = ?, cancel_missing_message_en_us = ?,
          cancel_success_message_pt_br = ?, cancel_success_message_pt_pt = ?, cancel_success_message_en_us = ?,
          repeat_code_message_pt_br = ?, repeat_code_message_pt_pt = ?, repeat_code_message_en_us = ?,
          no_code_to_repeat_message_pt_br = ?, no_code_to_repeat_message_pt_pt = ?, no_code_to_repeat_message_en_us = ?,
          error_message_pt_br = ?, error_message_pt_pt = ?, error_message_en_us = ?, updated_at = CURRENT_TIMESTAMP
        WHERE id = ? AND user_id = ?
      `).run(
        input.name,
        input.businessName,
        input.niche,
        input.reservationSubject,
        input.language,
        input.initialMessage,
        input.confirmationMessage,
        input.endCallMessage,
        input.messages.initial_message_pt_br,
        input.messages.initial_message_pt_pt,
        input.messages.initial_message_en_us,
        input.messages.confirmation_message_pt_br,
        input.messages.confirmation_message_pt_pt,
        input.messages.confirmation_message_en_us,
        input.messages.end_call_message_pt_br,
        input.messages.end_call_message_pt_pt,
        input.messages.end_call_message_en_us,
        input.messages.ask_time_message_pt_br,
        input.messages.ask_time_message_pt_pt,
        input.messages.ask_time_message_en_us,
        input.messages.no_slots_message_pt_br,
        input.messages.no_slots_message_pt_pt,
        input.messages.no_slots_message_en_us,
        input.messages.cancel_missing_message_pt_br,
        input.messages.cancel_missing_message_pt_pt,
        input.messages.cancel_missing_message_en_us,
        input.messages.cancel_success_message_pt_br,
        input.messages.cancel_success_message_pt_pt,
        input.messages.cancel_success_message_en_us,
        input.messages.repeat_code_message_pt_br,
        input.messages.repeat_code_message_pt_pt,
        input.messages.repeat_code_message_en_us,
        input.messages.no_code_to_repeat_message_pt_br,
        input.messages.no_code_to_repeat_message_pt_pt,
        input.messages.no_code_to_repeat_message_en_us,
        input.messages.error_message_pt_br,
        input.messages.error_message_pt_pt,
        input.messages.error_message_en_us,
        agentId,
        input.userId,
      );
    } else {
      const result = db.prepare(`
        INSERT INTO agents (
          user_id, name, business_name, niche, reservation_subject, language,
          initial_message, confirmation_message, end_call_message,
          initial_message_pt_br, initial_message_pt_pt, initial_message_en_us,
          confirmation_message_pt_br, confirmation_message_pt_pt, confirmation_message_en_us,
          end_call_message_pt_br, end_call_message_pt_pt, end_call_message_en_us,
          ask_time_message_pt_br, ask_time_message_pt_pt, ask_time_message_en_us,
          no_slots_message_pt_br, no_slots_message_pt_pt, no_slots_message_en_us,
          cancel_missing_message_pt_br, cancel_missing_message_pt_pt, cancel_missing_message_en_us,
          cancel_success_message_pt_br, cancel_success_message_pt_pt, cancel_success_message_en_us,
          repeat_code_message_pt_br, repeat_code_message_pt_pt, repeat_code_message_en_us,
          no_code_to_repeat_message_pt_br, no_code_to_repeat_message_pt_pt, no_code_to_repeat_message_en_us,
          error_message_pt_br, error_message_pt_pt, error_message_en_us
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
      `).run(
        input.userId,
        input.name,
        input.businessName,
        input.niche,
        input.reservationSubject,
        input.language,
        input.initialMessage,
        input.confirmationMessage,
        input.endCallMessage,
        input.messages.initial_message_pt_br,
        input.messages.initial_message_pt_pt,
        input.messages.initial_message_en_us,
        input.messages.confirmation_message_pt_br,
        input.messages.confirmation_message_pt_pt,
        input.messages.confirmation_message_en_us,
        input.messages.end_call_message_pt_br,
        input.messages.end_call_message_pt_pt,
        input.messages.end_call_message_en_us,
        input.messages.ask_time_message_pt_br,
        input.messages.ask_time_message_pt_pt,
        input.messages.ask_time_message_en_us,
        input.messages.no_slots_message_pt_br,
        input.messages.no_slots_message_pt_pt,
        input.messages.no_slots_message_en_us,
        input.messages.cancel_missing_message_pt_br,
        input.messages.cancel_missing_message_pt_pt,
        input.messages.cancel_missing_message_en_us,
        input.messages.cancel_success_message_pt_br,
        input.messages.cancel_success_message_pt_pt,
        input.messages.cancel_success_message_en_us,
        input.messages.repeat_code_message_pt_br,
        input.messages.repeat_code_message_pt_pt,
        input.messages.repeat_code_message_en_us,
        input.messages.no_code_to_repeat_message_pt_br,
        input.messages.no_code_to_repeat_message_pt_pt,
        input.messages.no_code_to_repeat_message_en_us,
        input.messages.error_message_pt_br,
        input.messages.error_message_pt_pt,
        input.messages.error_message_en_us,
      );
      agentId = Number(result.lastInsertRowid);
    }

    db.prepare("DELETE FROM agent_fields WHERE agent_id = ?").run(agentId);
    const insertField = db.prepare(`
      INSERT INTO agent_fields (
        agent_id, flow, field_key, endpoint_key, field_type, label, question,
        question_pt_br, question_pt_pt, question_en_us, required, sort_order
      ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    `);

    for (const field of input.fields) {
      insertField.run(
        agentId,
        field.flow,
        field.fieldKey,
        field.endpointKey,
        field.fieldType,
        field.label,
        field.questionPtBr,
        field.questionPtBr,
        field.questionPtPt,
        field.questionEnUs,
        field.required ? 1 : 0,
        field.sortOrder,
      );
    }

    db.prepare(`
      INSERT INTO agent_endpoints (
        agent_id, availability_url, availability_date_param, availability_party_size_param,
        create_reservation_url, cancel_reservation_url, auth_header_name, auth_header_value
      ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
      ON CONFLICT(agent_id) DO UPDATE SET
        availability_url = excluded.availability_url,
        availability_date_param = excluded.availability_date_param,
        availability_party_size_param = excluded.availability_party_size_param,
        create_reservation_url = excluded.create_reservation_url,
        cancel_reservation_url = excluded.cancel_reservation_url,
        auth_header_name = excluded.auth_header_name,
        auth_header_value = excluded.auth_header_value,
        updated_at = CURRENT_TIMESTAMP
    `).run(
      agentId,
      input.endpoints.availabilityUrl,
      input.endpoints.availabilityDateParam,
      input.endpoints.availabilityPartySizeParam,
      input.endpoints.createReservationUrl,
      input.endpoints.cancelReservationUrl,
      input.endpoints.authHeaderName,
      input.endpoints.authHeaderValue,
    );

    return agentId;
  });

  return transaction();
}

export default db;
