import re
import unicodedata
from datetime import date, timedelta


def normalize_text(text: str) -> str:
    normalized = unicodedata.normalize("NFD", text.lower())
    return "".join(char for char in normalized if unicodedata.category(char) != "Mn")


def spell_reservation_code(code: str) -> str:
    return " ".join(code.upper())


NUMBER_WORDS = {
    "zero": 0,
    "um": 1, "uma": 1, "one": 1,
    "dois": 2, "duas": 2, "two": 2,
    "tres": 3, "three": 3,
    "quatro": 4, "four": 4,
    "cinco": 5, "five": 5,
    "seis": 6, "six": 6,
    "sete": 7, "seven": 7,
    "oito": 8, "eight": 8,
    "nove": 9, "nine": 9,
    "dez": 10, "ten": 10,
    "onze": 11, "eleven": 11,
    "doze": 12, "twelve": 12,
    "treze": 13, "thirteen": 13,
    "quatorze": 14, "catorze": 14, "fourteen": 14,
    "quinze": 15, "fifteen": 15,
    "dezesseis": 16, "dezasseis": 16, "sixteen": 16,
    "dezessete": 17, "dezassete": 17, "seventeen": 17,
    "dezoito": 18, "eighteen": 18,
    "dezenove": 19, "dezanove": 19, "nineteen": 19,
    "vinte": 20, "twenty": 20,
}


def number_from_text(token: str):
    token = normalize_text(str(token)).strip()
    if token.isdigit():
        return int(token)
    if token in NUMBER_WORDS:
        return NUMBER_WORDS[token]
    match = re.match(r"^vinte\s+e\s+(um|uma|dois|duas|tres)$", token)
    if match:
        return 20 + NUMBER_WORDS[match.group(1)]
    return None


def is_affirmative_response(text: str) -> bool:
    normalized = normalize_text(text)
    return any(term in normalized for term in [
        "sim", "correto", "certo", "confirmo", "pode confirmar", "pode sim", "isso mesmo",
        "esta certo", "ta certo", "perfeito", "yes", "correct", "confirm", "go ahead",
    ])


def is_negative_response(text: str) -> bool:
    normalized = normalize_text(text)
    return any(term in normalized for term in [
        "nao", "errado", "incorreto", "cancelar", "mudar", "alterar", "not", "no", "wrong", "change",
    ])


def detect_language_choice(text: str):
    normalized = normalize_text(text)

    if any(term in normalized for term in ["brasil", "brasileiro", "brasileira", "pt br"]):
        return "pt_br"
    if any(term in normalized for term in ["portugal", "portugues de portugal", "pt pt", "europeu", "europeia"]):
        return "pt_pt"
    if any(term in normalized for term in ["ingles", "english", "americano", "americana", "american"]):
        return "en_us"
    return None


def parse_email(text: str):
    normalized = normalize_text(text)

    def normalize_email_domain(candidate: str) -> str:
        return re.sub(
            r"@(g(?:u|o)?e?m(?:e|a)?i(?:o|l)|gemail|gemeio|guemeio|gmeio|gmai|gmail)(?=\.|com\b|pt\b|$)",
            "@gmail",
            candidate,
        )

    candidates = [text, normalized]

    spoken = normalized
    spoken = re.sub(r"\s+", "", spoken)
    spoken = spoken.replace("arroba", "@")
    spoken = spoken.replace("at", "@")
    spoken = spoken.replace("pontocom", ".com")
    spoken = spoken.replace("dotcom", ".com")
    spoken = spoken.replace("ponto", ".")
    spoken = spoken.replace("dot", ".")
    spoken = spoken.replace("virgula", ".")
    spoken = normalize_email_domain(spoken)
    spoken = re.sub(r"@(gmail|hotmail|outlook|icloud|yahoo)com\b", r"@\1.com", spoken)
    spoken = re.sub(r"@(gmail|hotmail|outlook|icloud|yahoo)pt\b", r"@\1.pt", spoken)
    candidates.append(spoken)

    spaced = normalized
    spaced = re.sub(r"\b(?:arroba|at)\b", "@", spaced)
    spaced = re.sub(r"\b(?:ponto|dot|virgula)\b", ".", spaced)
    spaced = re.sub(r"\s+", "", spaced)
    spaced = normalize_email_domain(spaced)
    spaced = re.sub(r"@(gmail|hotmail|outlook|icloud|yahoo)com\b", r"@\1.com", spaced)
    spaced = re.sub(r"@(gmail|hotmail|outlook|icloud|yahoo)pt\b", r"@\1.pt", spaced)
    candidates.append(spaced)

    for candidate in candidates:
        match = re.search(r"[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}", candidate, re.IGNORECASE)
        if match:
            return match.group(0).lower()

    match = re.search(r"([a-z0-9._%+-]+)@([a-z0-9-]+)\s+([a-z]{2,})", spoken, re.IGNORECASE)
    if match:
        return f"{match.group(1)}@{match.group(2)}.{match.group(3)}".lower()

    return match.group(0).lower() if match else None


def parse_phone(text: str):
    digits = re.sub(r"\D", "", text)
    return digits if len(digits) >= 7 else None


def parse_party_size(text: str, allow_bare_number=False):
    normalized = normalize_text(text)
    has_people_context = any(term in normalized for term in ["pessoa", "pessoas", "person", "people", "guest", "guests", "pax"])

    if not has_people_context and not allow_bare_number:
        return None

    grouped_total = 0
    grouped_pattern = r"\b(\d{1,2}|zero|um|uma|dois|duas|tres|quatro|cinco|seis|sete|oito|nove|dez|one|two|three|four|five|six|seven|eight|nine|ten)\s+(?:adulto|adultos|crianca|criancas|criança|crianças|pessoa|pessoas|person|people|guest|guests)\b"
    for match in re.finditer(grouped_pattern, normalized):
        value = number_from_text(match.group(1))
        if value is not None:
            grouped_total += value
    if grouped_total:
        return grouped_total

    number_match = re.search(r"\b(\d{1,2})\b", normalized)

    if number_match:
        return int(number_match.group(1))

    for word, value in NUMBER_WORDS.items():
        if re.search(rf"\b{word}\b", normalized):
            return value

    return None


def parse_date(text: str):
    normalized = normalize_text(text)
    today = date.today()

    if "amanha" in normalized or "tomorrow" in normalized:
        return (today + timedelta(days=1)).isoformat()

    if "hoje" in normalized or "today" in normalized:
        return today.isoformat()

    weekdays = {
        "segunda": 0, "segunda feira": 0, "monday": 0,
        "terca": 1, "terca feira": 1, "tuesday": 1,
        "quarta": 2, "quarta feira": 2, "wednesday": 2,
        "quinta": 3, "quinta feira": 3, "thursday": 3,
        "sexta": 4, "sexta feira": 4, "friday": 4,
        "sabado": 5, "saturday": 5,
        "domingo": 6, "sunday": 6,
    }
    for weekday_name, weekday_index in weekdays.items():
        if re.search(rf"\b{re.escape(weekday_name)}\b", normalized):
            days_ahead = (weekday_index - today.weekday()) % 7
            if days_ahead == 0:
                days_ahead = 7
            return (today + timedelta(days=days_ahead)).isoformat()

    iso_match = re.search(r"\b(20\d{2})-(\d{2})-(\d{2})\b", text)
    if iso_match:
        return iso_match.group(0)

    local_match = re.search(r"\b(\d{1,2})[/-](\d{1,2})(?:[/-](\d{2,4}))?\b", text)
    if local_match:
        day = int(local_match.group(1))
        month = int(local_match.group(2))
        year = int(local_match.group(3) or date.today().year)
        if year < 100:
            year += 2000
        return date(year, month, day).isoformat()

    month_names = {
        "janeiro": 1, "january": 1,
        "fevereiro": 2, "february": 2,
        "marco": 3, "march": 3,
        "abril": 4, "april": 4,
        "maio": 5, "may": 5,
        "junho": 6, "june": 6,
        "julho": 7, "july": 7,
        "agosto": 8, "august": 8,
        "setembro": 9, "september": 9,
        "outubro": 10, "october": 10,
        "novembro": 11, "november": 11,
        "dezembro": 12, "december": 12,
    }
    month_pattern = "|".join(month_names)
    spoken_month_match = re.search(rf"\b(?:dia\s+)?(\d{{1,2}})\s+(?:de\s+)?({month_pattern})(?:\s+(?:de\s+)?(\d{{2,4}}))?\b", normalized)
    if spoken_month_match:
        day = int(spoken_month_match.group(1))
        month = month_names[spoken_month_match.group(2)]
        year_text = spoken_month_match.group(3)
        year = int(year_text) if year_text else today.year
        if year < 100:
            year += 2000
        parsed = date(year, month, day)
        if not year_text and parsed < today:
            parsed = date(year + 1, month, day)
        return parsed.isoformat()

    day_only_match = re.search(r"\bdia\s+(\d{1,2})\b", normalized)
    if day_only_match:
        day = int(day_only_match.group(1))
        year = today.year
        month = today.month
        parsed = date(year, month, day)
        if parsed < today:
            month += 1
            if month == 13:
                month = 1
                year += 1
            parsed = date(year, month, day)
        return parsed.isoformat()

    return None


def parse_time(text: str, allow_bare_hour=False):
    normalized = normalize_text(text)
    normalized = normalized.replace("às", "as")

    if "meio dia" in normalized or "meio-dia" in normalized or "noon" in normalized:
        return "12:00"
    if "meia noite" in normalized or "meia-noite" in normalized or "midnight" in normalized:
        return "00:00"

    period_hint = None
    if any(term in normalized for term in ["noite", "evening", "night"]):
        period_hint = "pm"
    elif any(term in normalized for term in ["tarde", "afternoon"]):
        period_hint = "pm"
    elif any(term in normalized for term in ["manha", "morning", "madrugada"]):
        period_hint = "am"

    def format_time(hours: int, minutes: int = 0) -> str:
        if period_hint == "pm" and 1 <= hours <= 11:
            hours += 12
        if period_hint == "am" and hours == 12:
            hours = 0
        return f"{hours:02d}:{minutes:02d}"

    spoken_match = re.search(
        r"\b(?:as|at)?\s*([01]?\d|2[0-3])\s*(?:e|and)\s*([0-5]?\d)\b",
        normalized,
    )
    if spoken_match:
        hours = int(spoken_match.group(1))
        minutes = int(spoken_match.group(2))
        return format_time(hours, minutes)

    hour_word_pattern = "|".join(sorted((re.escape(word) for word in NUMBER_WORDS), key=len, reverse=True))
    word_hour_match = re.search(rf"\b(?:as|at)?\s*({hour_word_pattern}|vinte\s+e\s+(?:um|uma|dois|duas|tres))\b", normalized)
    if word_hour_match:
        hours = number_from_text(word_hour_match.group(1))
        if hours is not None and 0 <= hours <= 23:
            return format_time(hours)

    hour_word_match = re.search(
        r"\b(?:as|at)?\s*([01]?\d|2[0-3])\s*(?:h|hr|hrs|hora|horas|hras)\b",
        normalized,
    )
    if hour_word_match:
        hours = int(hour_word_match.group(1))
        return format_time(hours)

    match = re.search(r"\b(?:as|at)\s+([01]?\d|2[0-3])(?::|h)?([0-5]\d)?\b", normalized)

    if not match:
        match = re.search(r"\b([01]?\d|2[0-3])(?::|h)([0-5]\d)?\b", normalized)

    if not match and allow_bare_hour:
        match = re.search(r"\b([01]?\d|2[0-3])\b", normalized)

    if not match:
        return None

    hours = int(match.group(1))
    minute_text = match.group(2) if match.lastindex and match.lastindex >= 2 else None
    minutes = int(minute_text or 0)
    return format_time(hours, minutes)


def parse_reservation_code(text: str):
    normalized = normalize_text(text).upper()
    code_alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    ignored_words = {"CANCELAR", "DESMARCAR", "RESERVA", "BOOKING", "CANCEL"}

    for match in re.finditer(rf"\b[{code_alphabet}]{{8}}\b", normalized):
        candidate = match.group(0)
        if candidate not in ignored_words:
            return candidate

    spelled_parts = re.findall(rf"\b([{code_alphabet}])\b", normalized)
    if len(spelled_parts) >= 8:
        return "".join(spelled_parts[:8])

    return None


def is_repeat_reservation_code_request(text: str) -> bool:
    normalized = normalize_text(text)
    has_repeat = any(term in normalized for term in ["repete", "repetir", "repita", "diz de novo", "diga de novo", "fala de novo", "fale de novo", "novamente", "again", "repeat"])
    has_code_context = any(term in normalized for term in ["numero", "codigo", "reserva", "reservation", "code", "number"])
    return has_repeat and has_code_context


def is_end_call_request(text: str) -> bool:
    normalized = normalize_text(text)
    return any(term in normalized for term in [
        "desligar",
        "pode desligar",
        "encerrar chamada",
        "finalizar chamada",
        "terminar chamada",
        "tchau",
        "ate logo",
        "adeus",
        "bye",
        "goodbye",
        "hang up",
        "end call",
    ])


def end_call_message(language_code: str) -> str:
    messages = {
        "pt_br": "Vou desligar. Caso queira fazer a reserva, ligue novamente.",
        "pt_pt": "Vou desligar. Caso queira fazer a reserva, ligue novamente.",
        "en_us": "I will hang up now. If you would like to make a reservation, please call again.",
    }
    return messages.get(language_code, messages["pt_br"])
