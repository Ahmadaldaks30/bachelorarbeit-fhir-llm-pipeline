import json
from pathlib import Path
from typing import Any

from ollama import chat


PROMPT_PATH = (
    Path(__file__).resolve().parent.parent
    / "prompts"
    / "medical_extraction_prompt.txt"
)


def load_prompt_template() -> str:
    """
    Lädt die Prompt-Vorlage aus der Datei.
    """

    if not PROMPT_PATH.exists():
        raise FileNotFoundError(
            "Die Prompt-Datei wurde nicht gefunden: "
            f"{PROMPT_PATH}"
        )

    return PROMPT_PATH.read_text(
        encoding="utf-8"
    )


def build_prompt(text: str) -> str:
    """
    Erstellt aus der Prompt-Vorlage und dem medizinischen
    Freitext den vollständigen Prompt.
    """

    prompt_template = load_prompt_template()

    if "{TEXT}" not in prompt_template:
        raise ValueError(
            "Die Prompt-Vorlage enthält keinen "
            "{TEXT}-Platzhalter."
        )

    return prompt_template.replace(
        "{TEXT}",
        text,
    )


def extract_json_from_response(
    llm_response: str,
    model_name: str,
) -> dict[str, Any]:
    """
    Extrahiert das JSON-Objekt aus der Modellantwort.
    """

    start = llm_response.find("{")
    end = llm_response.rfind("}")

    if start == -1 or end == -1 or end < start:
        raise ValueError(
            f"In der Antwort des Modells '{model_name}' "
            "wurde kein JSON-Objekt gefunden."
        )

    json_text = llm_response[start:end + 1]

    try:
        result = json.loads(json_text)

    except json.JSONDecodeError as error:
        raise ValueError(
            f"Die Antwort des Modells '{model_name}' "
            "enthält kein gültiges JSON."
        ) from error

    if not isinstance(result, dict):
        raise ValueError(
            f"Das Modell '{model_name}' hat kein "
            "JSON-Objekt zurückgegeben."
        )

    return result


def normalize_text_value(
    value: Any,
) -> str | None:
    """
    Normalisiert optionale Textwerte.

    Leere Texte werden in None umgewandelt.
    """

    if value is None:
        return None

    text = str(value).strip()

    if not text:
        return None

    return text


def normalize_numeric_value(
    value: Any,
) -> int | float | None:
    """
    Wandelt numerische Modellwerte in echte Zahlen um.

    Beispiele:
        "175"  wird zu 175
        "39,1" wird zu 39.1
        "8.4"  wird zu 8.4
    """

    if isinstance(value, bool):
        return None

    if isinstance(value, int):
        return value

    if isinstance(value, float):
        return value

    if not isinstance(value, str):
        return None

    normalized_value = value.strip()

    if not normalized_value:
        return None

    normalized_value = normalized_value.replace(
        ",",
        ".",
    )

    try:
        number = float(normalized_value)

    except ValueError:
        return None

    if number.is_integer():
        return int(number)

    return number


def normalize_condition_status(
    status: Any,
) -> str:
    """
    Normalisiert den Diagnosestatus.
    """

    allowed_statuses = {
        "confirmed",
        "negated",
        "uncertain",
    }

    normalized_status = str(
        status or "confirmed"
    ).strip().lower()

    if normalized_status not in allowed_statuses:
        return "confirmed"

    return normalized_status


def normalize_result(
    medical_information: dict[str, Any],
) -> dict[str, Any]:
    """
    Ergänzt fehlende Hauptfelder und normalisiert
    die vom Modell zurückgegebenen Werte.
    """

    patient = medical_information.get(
        "patient"
    )

    if not isinstance(patient, dict):
        patient = {}

    normalized_patient = {
        "first_name": normalize_text_value(
            patient.get("first_name")
        ),
        "last_name": normalize_text_value(
            patient.get("last_name")
        ),
        "birth_date": normalize_text_value(
            patient.get("birth_date")
        ),
    }

    normalized_conditions: list[dict[str, Any]] = []
    condition_keys: set[tuple[str, str]] = set()

    raw_conditions = medical_information.get(
        "conditions",
        [],
    )

    if isinstance(raw_conditions, list):
        for condition in raw_conditions:
            if not isinstance(condition, dict):
                continue

            text = normalize_text_value(
                condition.get("text")
            )

            if text is None:
                continue

            status = normalize_condition_status(
                condition.get("status")
            )

            condition_key = (
                text.casefold(),
                status,
            )

            if condition_key in condition_keys:
                continue

            condition_keys.add(condition_key)

            normalized_conditions.append(
                {
                    "text": text,
                    "status": status,
                }
            )

    normalized_observations: list[dict[str, Any]] = []
    observation_keys: set[tuple[str, int | float, str]] = set()

    raw_observations = medical_information.get(
        "observations",
        [],
    )

    if isinstance(raw_observations, list):
        for observation in raw_observations:
            if not isinstance(observation, dict):
                continue

            text = normalize_text_value(
                observation.get("text")
            )

            value = normalize_numeric_value(
                observation.get("value")
            )

            unit = normalize_text_value(
                observation.get("unit")
            )

            if text is None:
                continue

            if value is None:
                continue

            normalized_unit = unit or ""

            observation_key = (
                text.casefold(),
                value,
                normalized_unit.casefold(),
            )

            if observation_key in observation_keys:
                continue

            observation_keys.add(
                observation_key
            )

            normalized_observations.append(
                {
                    "text": text,
                    "value": value,
                    "unit": normalized_unit,
                }
            )

    normalized_procedures: list[dict[str, str]] = []
    procedure_keys: set[str] = set()

    raw_procedures = medical_information.get(
        "procedures",
        [],
    )

    if isinstance(raw_procedures, list):
        for procedure in raw_procedures:
            if not isinstance(procedure, dict):
                continue

            text = normalize_text_value(
                procedure.get("text")
            )

            if text is None:
                continue

            procedure_key = text.casefold()

            if procedure_key in procedure_keys:
                continue

            procedure_keys.add(procedure_key)

            normalized_procedures.append(
                {
                    "text": text,
                }
            )

    return {
        "patient": normalized_patient,
        "conditions": normalized_conditions,
        "observations": normalized_observations,
        "procedures": normalized_procedures,
    }


def extract_information_with_llm(
    text: str,
    model_name: str,
) -> dict[str, Any]:
    """
    Extrahiert medizinische Informationen mit einem
    lokal über Ollama ausgeführten Sprachmodell.

    Parameter:
        text:
            Medizinischer Freitext.

        model_name:
            Name des installierten Ollama-Modells,
            beispielsweise "llama3.1:latest"
            oder "mistral:latest".

    Rückgabe:
        Dictionary mit Patientendaten, Diagnosen,
        Beobachtungen und Maßnahmen.
    """

    if not isinstance(text, str):
        raise TypeError(
            "Der medizinische Freitext muss ein String sein."
        )

    if not text.strip():
        raise ValueError(
            "Der medizinische Freitext ist leer."
        )

    if not isinstance(model_name, str):
        raise TypeError(
            "Der Modellname muss ein String sein."
        )

    if not model_name.strip():
        raise ValueError(
            "Es wurde kein Ollama-Modell angegeben."
        )

    prompt = build_prompt(text)

    try:
        response = chat(
            model=model_name,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "Du bist ein medizinisches "
                        "Informationsextraktionssystem. "
                        "Extrahiere ausschließlich Informationen "
                        "aus dem übergebenen medizinischen Text. "
                        "Erfinde keine Informationen. "
                        "Übernimm keine Inhalte aus Regeln, "
                        "Beispielen oder früheren Fällen. "
                        "Konkrete Werte dürfen nur ausgegeben "
                        "werden, wenn sie im Freitext stehen. "
                        "Gib ausschließlich ein gültiges "
                        "JSON-Objekt zurück."
                    ),
                },
                {
                    "role": "user",
                    "content": prompt,
                },
            ],
            format="json",
            options={
                "temperature": 0,
            },
        )

    except Exception as error:
        raise RuntimeError(
            f"Die Anfrage an das Ollama-Modell "
            f"'{model_name}' ist fehlgeschlagen."
        ) from error

    llm_response = response.message.content

    print("\n===================================")
    print(f"ROHANTWORT VON {model_name}")
    print("===================================")
    print(llm_response)
    print("===================================\n")

    if not llm_response or not llm_response.strip():
        raise ValueError(
            f"Das Modell '{model_name}' hat eine "
            "leere Antwort zurückgegeben."
        )

    medical_information = extract_json_from_response(
        llm_response=llm_response,
        model_name=model_name,
    )

    return normalize_result(
        medical_information
    )