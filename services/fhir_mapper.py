from typing import Any
from uuid import uuid4


def create_full_url() -> str:
    """
    Erzeugt eine eindeutige URN für einen Bundle-Eintrag.
    """

    return f"urn:uuid:{uuid4()}"


def create_patient(
    first_name: str | None,
    last_name: str | None,
    birth_date: str | None = None,
) -> dict[str, Any]:
    """
    Erstellt eine FHIR-Patient-Ressource.
    """

    patient: dict[str, Any] = {
        "resourceType": "Patient",
        "name": [
            {
                "family": last_name or "",
                "given": [first_name or ""],
            }
        ],
    }

    if birth_date:
        patient["birthDate"] = birth_date

    return patient


def create_condition(
    condition_data: dict[str, Any],
    patient_full_url: str,
) -> dict[str, Any]:

    condition_text = str(
        condition_data.get("text", "")
    ).strip()

    status = condition_data.get(
        "status",
        "confirmed",
    )

    status_mapping = {
        "confirmed": {
            "code": "confirmed",
            "display": "Confirmed",
        },
        "negated": {
            "code": "refuted",
            "display": "Refuted",
        },
        "uncertain": {
            "code": "provisional",
            "display": "Provisional",
        },
    }

    mapped_status = status_mapping.get(
        status,
        status_mapping["confirmed"],
    )

    return {
        "resourceType": "Condition",
        "subject": {
            "reference": patient_full_url,
        },
        "verificationStatus": {
            "coding": [
                {
                    "system": (
                        "http://terminology.hl7.org/"
                        "CodeSystem/condition-ver-status"
                    ),
                    "code": mapped_status["code"],
                    "display": mapped_status["display"],
                }
            ]
        },
        "code": {
            "text": condition_text,
        },
    }


def create_observation(
    observation_data: dict[str, Any],
    patient_full_url: str,
) -> dict[str, Any]:

    observation_text = str(
        observation_data.get("text", "")
    ).strip()

    observation_resource: dict[str, Any] = {
        "resourceType": "Observation",
        "status": "final",
        "subject": {
            "reference": patient_full_url,
        },
        "code": {
            "text": observation_text,
        },
    }

    value = observation_data.get("value")
    unit = str(
        observation_data.get("unit", "")
    ).strip()

    if value is not None:
        observation_resource["valueQuantity"] = {
            "value": value,
        }

        if unit:
            observation_resource[
                "valueQuantity"
            ]["unit"] = unit

    return observation_resource


def create_procedure(
    procedure_data: dict[str, Any],
    patient_full_url: str,
) -> dict[str, Any]:

    procedure_text = str(
        procedure_data.get("text", "")
    ).strip()

    return {
        "resourceType": "Procedure",
        "status": "completed",
        "subject": {
            "reference": patient_full_url,
        },
        "code": {
            "text": procedure_text,
        },
    }


def create_bundle(
    medical_information: dict[str, Any],
) -> dict[str, Any]:
    """
    Erstellt ein FHIR-Bundle aus extrahierten Informationen.

    Erwartete Struktur:

    {
        "patient": {
            "first_name": "...",
            "last_name": "...",
            "birth_date": "YYYY-MM-DD"
        },
        "conditions": [
            {
                "text": "...",
                "status": "confirmed"
            }
        ],
        "observations": [
            {
                "text": "...",
                "value": 8.4,
                "unit": "%"
            }
        ],
        "procedures": [
            {
                "text": "..."
            }
        ]
    }
    """

    if not isinstance(
        medical_information,
        dict,
    ):
        raise ValueError(
            "medical_information muss ein Dictionary sein."
        )

    entries: list[dict[str, Any]] = []

    patient_data = medical_information.get(
        "patient",
        {},
    )

    if not isinstance(
        patient_data,
        dict,
    ):
        patient_data = {}

    patient_full_url = create_full_url()

    patient = create_patient(
        first_name=patient_data.get(
            "first_name"
        ),
        last_name=patient_data.get(
            "last_name"
        ),
        birth_date=patient_data.get(
            "birth_date"
        ),
    )

    entries.append(
        {
            "fullUrl": patient_full_url,
            "resource": patient,
        }
    )

    conditions = medical_information.get(
        "conditions",
        [],
    )

    if not isinstance(conditions, list):
        conditions = []

    for condition_data in conditions:
        if not isinstance(
            condition_data,
            dict,
        ):
            continue

        if not str(
            condition_data.get("text", "")
        ).strip():
            continue

        condition = create_condition(
            condition_data=condition_data,
            patient_full_url=patient_full_url,
        )

        entries.append(
            {
                "fullUrl": create_full_url(),
                "resource": condition,
            }
        )

    observations = medical_information.get(
        "observations",
        [],
    )

    if not isinstance(observations, list):
        observations = []

    for observation_data in observations:
        if not isinstance(
            observation_data,
            dict,
        ):
            continue

        if not str(
            observation_data.get("text", "")
        ).strip():
            continue

        observation = create_observation(
            observation_data=observation_data,
            patient_full_url=patient_full_url,
        )

        entries.append(
            {
                "fullUrl": create_full_url(),
                "resource": observation,
            }
        )

    procedures = medical_information.get(
        "procedures",
        [],
    )

    if not isinstance(procedures, list):
        procedures = []

    for procedure_data in procedures:
        if not isinstance(
            procedure_data,
            dict,
        ):
            continue

        if not str(
            procedure_data.get("text", "")
        ).strip():
            continue

        procedure = create_procedure(
            procedure_data=procedure_data,
            patient_full_url=patient_full_url,
        )

        entries.append(
            {
                "fullUrl": create_full_url(),
                "resource": procedure,
            }
        )

    return {
        "resourceType": "Bundle",
        "type": "collection",
        "entry": entries,
    }