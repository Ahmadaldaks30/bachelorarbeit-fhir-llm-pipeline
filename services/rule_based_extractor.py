import re
from datetime import datetime
from typing import Any

from services.context_checker import check_context


CONDITIONS = {
    "Diabetes mellitus Typ 2": [
        r"\bdiabetes\s+mellitus\s+typ[\s-]*2\b",
        r"\bdiabetes\s+typ[\s-]*2\b",
        r"\btyp[\s-]*2[\s-]*diabetes\b",
    ],
    "Arterielle Hypertonie": [
        r"\barterielle\s+hypertonie\b",
        r"\bessenzielle\s+hypertonie\b",
        r"\bbluthochdruck\b",
    ],
    "Bakterielle Pneumonie": [
        r"\bbakterielle\s+pneumonie\b",
        r"\bbakterielle\s+lungenentzündung\b",
    ],
    "Asthma bronchiale": [
        r"\basthma\s+bronchiale\b",
    ],
    "Chronische Herzinsuffizienz": [
        r"\bchronische\s+herzinsuffizienz\b",
        r"\bchronische\s+herzschwäche\b",
    ],
    "Chronisch obstruktive Lungenerkrankung": [
        r"\bchronisch\s+obstruktive\s+lungenerkrankung\b",
        r"\bcopd\b",
    ],
    "Leberzirrhose": [
        r"\bleberzirrhose\b",
    ],
    "Vorhofflimmern": [
        r"\bvorhofflimmern\b",
    ],
    "Akuter Myokardinfarkt": [
        r"\bakuter\s+myokardinfarkt\b",
        r"\bakuter\s+herzinfarkt\b",
    ],
}


PROCEDURES = {
    "Blutuntersuchung": [
        r"\bblutuntersuchung\b",
        r"\bblutentnahme\b",
        r"\blaboruntersuchung\b",
        r"\blabordiagnostik\b",
    ],
    "Diabetologische Beratung": [
        r"\bdiabetologische\s+beratung\b",
        r"\bdiabetesberatung\b",
    ],
    "Elektrokardiographie": [
        r"\bekg\b",
        r"\belektrokardiograph(?:ie|isch\w*)\b",
    ],
    "Röntgenuntersuchung des Thorax": [
        r"\bröntgenuntersuchung\s+des\s+thorax\b",
        r"\bröntgenaufnahme\s+des\s+thorax\b",
        r"\bröntgen[\s-]*thorax\b",
        r"\bthorax[\s-]*röntgen\b",
        r"\bthoraxaufnahme\b",
    ],
    "Computertomographie": [
        r"\bcomputertomograph(?:ie|isch\w*)\b",
        r"\bct[\s-]*untersuchung\b",
        r"\bct\s+des\b",
    ],
    "Sonographie": [
        r"\bsonograph(?:ie|isch\w*)\b",
        r"\bultraschall(?:untersuchung)?\b",
    ],
    "Magnetresonanztomographie": [
        r"\bmagnetresonanztomograph(?:ie|isch\w*)\b",
        r"\bmrt[\s-]*untersuchung\b",
        r"\bmrt\s+des\b",
    ],
    "Blutdruckmessung": [
        r"\bblutdruckmessung\b",
        r"\bblutdruck\s+(?:wurde\s+)?gemessen\b",
        r"\bmessung\s+des\s+blutdrucks\b",
    ],
}


OBSERVATIONS = [
    {
        "text": "HbA1c",
        "pattern": (
            r"\bHbA1c(?:[\s-]*Wert)?"
            r"[^\d]{0,30}"
            r"(\d+(?:[.,]\d+)?)"
            r"\s*%"
        ),
        "unit": "%",
    },
    {
        "text": "CRP",
        "pattern": (
            r"\bCRP(?:[\s-]*Wert)?"
            r"[^\d]{0,30}"
            r"(\d+(?:[.,]\d+)?)"
            r"\s*mg\s*/?\s*l\b"
        ),
        "unit": "mg/l",
    },
    {
        "text": "Kreatinin",
        "pattern": (
            r"\bKreatinin(?:[\s-]*Wert)?"
            r"[^\d]{0,30}"
            r"(\d+(?:[.,]\d+)?)"
            r"\s*mg\s*/?\s*dl\b"
        ),
        "unit": "mg/dl",
    },
    {
        "text": "Hämoglobin",
        "pattern": (
            r"\b(?:Hämoglobin|Hb[\s-]*Wert)"
            r"[^\d]{0,30}"
            r"(\d+(?:[.,]\d+)?)"
            r"\s*g\s*/?\s*dl\b"
        ),
        "unit": "g/dl",
    },
    {
        "text": "Körpertemperatur",
        "pattern": (
            r"\b(?:Körpertemperatur|Temperatur)"
            r"[^\d]{0,30}"
            r"(\d+(?:[.,]\d+)?)"
            r"\s*°?\s*C\b"
        ),
        "unit": "°C",
    },
    {
        "text": "Sauerstoffsättigung",
        "pattern": (
            r"\b(?:Sauerstoffsättigung|SpO2|O2[\s-]*Sättigung)"
            r"[^\d]{0,30}"
            r"(\d+(?:[.,]\d+)?)"
            r"\s*%"
        ),
        "unit": "%",
    },
]


def normalize_number(value: str) -> int | float:
    """
    Wandelt einen deutschen oder internationalen Zahlenwert
    in eine echte Zahl um.

    Beispiele:
        "175"  -> 175
        "39,1" -> 39.1
        "8.4"  -> 8.4
    """
    normalized_value = value.strip().replace(",", ".")
    number = float(normalized_value)

    if number.is_integer():
        return int(number)

    return number


def normalize_whitespace(value: str) -> str:
    """
    Entfernt überflüssige Leerzeichen und Zeilenumbrüche.
    """
    return re.sub(r"\s+", " ", value).strip()


def add_unique_text_item(
    items: list[dict[str, str]],
    text: str,
) -> None:
    """
    Fügt ein Textelement nur hinzu, wenn noch kein
    identischer Eintrag vorhanden ist.
    """
    normalized_text = normalize_whitespace(text)
    comparison_value = normalized_text.casefold()

    for existing_item in items:
        existing_text = existing_item.get("text", "")

        if existing_text.casefold() == comparison_value:
            return

    items.append(
        {
            "text": normalized_text,
        }
    )


def extract_patient(text: str) -> dict[str, str | None]:
    """
    Extrahiert Vorname, Nachname und Geburtsdatum.
    """
    patient: dict[str, str | None] = {
        "first_name": None,
        "last_name": None,
        "birth_date": None,
    }

    name_match = re.search(
        (
            r"\bPatient(?:in)?\s*:\s*"
            r"([A-Za-zÄÖÜäöüß'-]+)\s+"
            r"([A-Za-zÄÖÜäöüß'-]+)"
        ),
        text,
        flags=re.IGNORECASE,
    )

    if name_match:
        patient["first_name"] = name_match.group(1)
        patient["last_name"] = name_match.group(2)

    birth_match = re.search(
        (
            r"\bGeburtsdatum\s*:\s*"
            r"(\d{1,2}\.\d{1,2}\.\d{4})"
        ),
        text,
        flags=re.IGNORECASE,
    )

    if birth_match:
        try:
            parsed_date = datetime.strptime(
                birth_match.group(1),
                "%d.%m.%Y",
            )

            patient["birth_date"] = parsed_date.strftime(
                "%Y-%m-%d"
            )

        except ValueError:
            patient["birth_date"] = None

    return patient


def extract_conditions(text: str) -> list[dict[str, str]]:
    """
    Erkennt Diagnosen über reguläre Ausdrucksmuster.

    Die Funktion check_context bestimmt anschließend, ob
    eine Diagnose bestätigt, verneint oder unsicher ist.
    """
    conditions: list[dict[str, str]] = []

    for canonical_name, patterns in CONDITIONS.items():
        for pattern in patterns:
            match = re.search(
                pattern,
                text,
                flags=re.IGNORECASE,
            )

            if not match:
                continue

            matched_text = match.group(0)

            status = check_context(
                text=text,
                matched_pattern=matched_text,
            )

            conditions.append(
                {
                    "text": canonical_name,
                    "status": status,
                }
            )

            break

    return conditions


def extract_standard_observations(
    text: str,
) -> list[dict[str, Any]]:
    """
    Extrahiert Laborwerte und Vitalparameter anhand der
    in OBSERVATIONS definierten Muster.
    """
    observations: list[dict[str, Any]] = []

    for definition in OBSERVATIONS:
        matches = re.finditer(
            definition["pattern"],
            text,
            flags=re.IGNORECASE,
        )

        for match in matches:
            value = normalize_number(
                match.group(1)
            )

            observation = {
                "text": definition["text"],
                "value": value,
                "unit": definition["unit"],
            }

            if observation not in observations:
                observations.append(observation)

    return observations


def extract_blood_pressure(
    text: str,
) -> list[dict[str, Any]]:
    """
    Erkennt einen Blutdruckwert und teilt ihn in einen
    systolischen und einen diastolischen Wert auf.

    Unterstützte Beispiele:
        Blutdruck 175/100 mmHg
        Blutdruckwert von 175/100 mmHg
        RR 175/100 mmHg
        Werte von 175/100 mmHg gemessen
    """
    blood_pressure_patterns = [
        (
            r"\b(?:Blutdruck|Blutdruckwert|RR)"
            r"[^\d]{0,40}"
            r"(\d{2,3})\s*/\s*(\d{2,3})"
            r"\s*(?:mm\s*Hg|mmHg)?"
        ),
        (
            r"\b(?:Wert|Werte)"
            r"[^\d]{0,25}"
            r"(\d{2,3})\s*/\s*(\d{2,3})"
            r"\s*(?:mm\s*Hg|mmHg)"
        ),
        (
            r"\b(\d{2,3})\s*/\s*(\d{2,3})"
            r"\s*(?:mm\s*Hg|mmHg)\b"
        ),
    ]

    for pattern in blood_pressure_patterns:
        match = re.search(
            pattern,
            text,
            flags=re.IGNORECASE,
        )

        if not match:
            continue

        systolic_value = int(match.group(1))
        diastolic_value = int(match.group(2))

        return [
            {
                "text": "Systolischer Blutdruck",
                "value": systolic_value,
                "unit": "mmHg",
            },
            {
                "text": "Diastolischer Blutdruck",
                "value": diastolic_value,
                "unit": "mmHg",
            },
        ]

    return []


def extract_observations(
    text: str,
) -> list[dict[str, Any]]:
    """
    Führt die Extraktion aller Messwerte zusammen.
    """
    observations = extract_standard_observations(text)

    blood_pressure_observations = extract_blood_pressure(
        text
    )

    for observation in blood_pressure_observations:
        if observation not in observations:
            observations.append(observation)

    return observations


def extract_defined_procedures(
    text: str,
) -> list[dict[str, str]]:
    """
    Extrahiert Untersuchungen und Beratungen anhand
    vordefinierter regulärer Ausdrucksmuster.
    """
    procedures: list[dict[str, str]] = []

    for canonical_name, patterns in PROCEDURES.items():
        for pattern in patterns:
            if not re.search(
                pattern,
                text,
                flags=re.IGNORECASE,
            ):
                continue

            add_unique_text_item(
                procedures,
                canonical_name,
            )

            break

    return procedures


def extract_medication_procedures(
    text: str,
) -> list[dict[str, str]]:
    """
    Extrahiert medikamentöse Therapien aus dem Freitext.

    Die Regel sucht nach typischen Therapieformulierungen und
    übernimmt Medikament sowie Dosierung aus dem Text.

    Beispiele:
        Therapie mit Amoxicillin
        Therapie mit Ramipril 5 mg einmal täglich
        Einleitung einer Therapie mit Metformin
        Behandlung mit Bisoprolol
    """
    medication_procedures: list[dict[str, str]] = []

    medication_patterns = [
        (
            r"\b(?:Einleitung|Beginn|Durchführung)"
            r"(?:\s+einer)?"
            r"\s+(?:medikamentösen\s+)?"
            r"(?:Therapie|Behandlung)"
            r"\s+mit\s+"
            r"([A-ZÄÖÜ][A-Za-zÄÖÜäöüß0-9-]*"
            r"(?:\s+\d+(?:[.,]\d+)?\s*"
            r"(?:mg|g|µg|ml))?"
            r"(?:\s+(?:einmal|zweimal|dreimal|"
            r"1-mal|2-mal|3-mal)\s+täglich)?)"
        ),
        (
            r"\b(?:medikamentöse|antibiotische)"
            r"\s+(?:Therapie|Behandlung)"
            r"\s+mit\s+"
            r"([A-ZÄÖÜ][A-Za-zÄÖÜäöüß0-9-]*"
            r"(?:\s+\d+(?:[.,]\d+)?\s*"
            r"(?:mg|g|µg|ml))?"
            r"(?:\s+(?:einmal|zweimal|dreimal|"
            r"1-mal|2-mal|3-mal)\s+täglich)?)"
        ),
        (
            r"\b(?:Therapie|Behandlung)"
            r"\s+mit\s+"
            r"([A-ZÄÖÜ][A-Za-zÄÖÜäöüß0-9-]*"
            r"(?:\s+\d+(?:[.,]\d+)?\s*"
            r"(?:mg|g|µg|ml))?"
            r"(?:\s+(?:einmal|zweimal|dreimal|"
            r"1-mal|2-mal|3-mal)\s+täglich)?)"
        ),
        (
            r"\b(?:Verordnung|Gabe)"
            r"\s+von\s+"
            r"([A-ZÄÖÜ][A-Za-zÄÖÜäöüß0-9-]*"
            r"(?:\s+\d+(?:[.,]\d+)?\s*"
            r"(?:mg|g|µg|ml))?"
            r"(?:\s+(?:einmal|zweimal|dreimal|"
            r"1-mal|2-mal|3-mal)\s+täglich)?)"
        ),
    ]

    for pattern in medication_patterns:
        matches = re.finditer(
            pattern,
            text,
            flags=re.IGNORECASE,
        )

        for match in matches:
            medication_information = normalize_whitespace(
                match.group(1)
            )

            medication_information = re.sub(
                r"[\s,.;:]+$",
                "",
                medication_information,
            )

            procedure_text = (
                "Medikamentöse Therapie mit "
                f"{medication_information}"
            )

            add_unique_text_item(
                medication_procedures,
                procedure_text,
            )

    return medication_procedures


def extract_procedures(
    text: str,
) -> list[dict[str, str]]:
    """
    Führt die regelbasierte Extraktion von Untersuchungen,
    Beratungen und medikamentösen Therapien zusammen.
    """
    procedures = extract_defined_procedures(text)

    medication_procedures = extract_medication_procedures(
        text
    )

    for procedure in medication_procedures:
        add_unique_text_item(
            procedures,
            procedure["text"],
        )

    return procedures


def extract_information(
    text: str,
) -> dict[str, Any]:
    """
    Führt alle regelbasierten Extraktionsschritte aus.
    """
    if not isinstance(text, str):
        raise TypeError(
            "Der Eingabetext muss ein String sein."
        )

    if not text.strip():
        raise ValueError(
            "Der Eingabetext ist leer."
        )

    return {
        "patient": extract_patient(text),
        "conditions": extract_conditions(text),
        "observations": extract_observations(text),
        "procedures": extract_procedures(text),
    }