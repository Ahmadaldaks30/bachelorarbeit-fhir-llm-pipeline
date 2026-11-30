import requests

from copy import deepcopy
from typing import Any
from uuid import uuid4


FHIR_SERVER_URL = "https://hapi.fhir.org/baseR4"

TEST_IDENTIFIER_SYSTEM = (
    "https://example.org/bachelorarbeit/fhir-test"
)


def prepare_test_patient(
    patient_resource: dict[str, Any],
) -> dict[str, Any]:
    """
    Erstellt eine Kopie der Patient-Ressource und
    ergänzt einen eindeutigen Identifier für den
    technischen Server-Test.

    Die ursprüngliche Patient-Ressource im Bundle
    wird dadurch nicht verändert.
    """

    patient = deepcopy(patient_resource)

    patient["identifier"] = [
        {
            "system": TEST_IDENTIFIER_SYSTEM,
            "value": str(uuid4()),
        }
    ]

    return patient


def create_patient(
    patient_resource: dict[str, Any],
) -> tuple[str, dict[str, Any]]:
    """
    Erstellt eine Patient-Ressource auf dem
    HAPI-FHIR-Testserver.

    Rückgabe:
    - vom Server vergebene Ressourcen-ID
    - Serverantwort als JSON
    """

    url = f"{FHIR_SERVER_URL}/Patient"

    response = requests.post(
        url,
        json=patient_resource,
        headers={
            "Content-Type": "application/fhir+json",
            "Accept": "application/fhir+json",
            "Prefer": "return=representation",
        },
        timeout=30,
    )

    if not response.ok:
        print("\nFHIR POST fehlgeschlagen")
        print(
            "Status Code:",
            response.status_code,
        )
        print("Serverantwort:")
        print(response.text)

    response.raise_for_status()

    created_resource = response.json()

    patient_id = created_resource.get("id")

    if not patient_id:
        raise ValueError(
            "Der FHIR-Server hat keine "
            "Patient-ID zurückgegeben."
        )

    return patient_id, created_resource


def read_patient(
    patient_id: str,
) -> dict[str, Any]:
    """
    Liest einen zuvor gespeicherten Patienten
    vom FHIR-Server.
    """

    url = (
        f"{FHIR_SERVER_URL}/Patient/"
        f"{patient_id}"
    )

    response = requests.get(
        url,
        headers={
            "Accept": "application/fhir+json",
        },
        timeout=30,
    )

    if not response.ok:
        print("\nFHIR GET fehlgeschlagen")
        print(
            "Status Code:",
            response.status_code,
        )
        print("Serverantwort:")
        print(response.text)

    response.raise_for_status()

    return response.json()


def delete_patient(
    patient_id: str,
) -> int:
    """
    Löscht einen zuvor gespeicherten Patienten
    vom FHIR-Server.
    """

    url = (
        f"{FHIR_SERVER_URL}/Patient/"
        f"{patient_id}"
    )

    response = requests.delete(
        url,
        headers={
            "Accept": "application/fhir+json",
        },
        timeout=30,
    )

    if not response.ok:
        print("\nFHIR DELETE fehlgeschlagen")
        print(
            "Status Code:",
            response.status_code,
        )
        print("Serverantwort:")
        print(response.text)

    response.raise_for_status()

    return response.status_code


def get_patient_from_bundle(
    bundle: dict[str, Any],
) -> dict[str, Any]:
    """
    Extrahiert die Patient-Ressource
    aus einem FHIR-Bundle.
    """

    for entry in bundle.get(
        "entry",
        [],
    ):
        resource = entry.get(
            "resource",
            {},
        )

        if (
            resource.get("resourceType")
            == "Patient"
        ):
            return resource

    raise ValueError(
        "Im FHIR-Bundle wurde keine "
        "Patient-Ressource gefunden."
    )


def verify_patient(
    original_patient: dict[str, Any],
    retrieved_patient: dict[str, Any],
) -> None:
    """
    Prüft, ob zentrale Patientendaten nach dem
    Abruf unverändert vorhanden sind.
    """

    original_name = original_patient.get(
        "name"
    )

    retrieved_name = retrieved_patient.get(
        "name"
    )

    original_birth_date = (
        original_patient.get(
            "birthDate"
        )
    )

    retrieved_birth_date = (
        retrieved_patient.get(
            "birthDate"
        )
    )

    if original_name != retrieved_name:
        raise ValueError(
            "Die Patientennamen stimmen "
            "nach dem Abruf nicht überein."
        )

    if (
        original_birth_date
        != retrieved_birth_date
    ):
        raise ValueError(
            "Die Geburtsdaten stimmen "
            "nach dem Abruf nicht überein."
        )

def test_patient_on_server(
    bundle: dict[str, Any],
) -> None:
    """
    Testet den REST-Ablauf:

    POST -> GET -> Prüfung

    Der Testpatient wird für Demonstrationszwecke
    nicht automatisch gelöscht.
    """

    original_patient = (
        get_patient_from_bundle(
            bundle
        )
    )

    test_patient = prepare_test_patient(
        original_patient
    )

    patient_id, _ = create_patient(
        test_patient
    )

    print(
        f"FHIR POST erfolgreich: "
        f"Patient/{patient_id}"
    )

    retrieved_patient = read_patient(
        patient_id
    )

    print(
        f"FHIR GET erfolgreich: "
        f"Patient/"
        f"{retrieved_patient['id']}"
    )

    verify_patient(
        original_patient=test_patient,
        retrieved_patient=retrieved_patient,
    )

    print(
        "FHIR Datenprüfung erfolgreich: "
        "Name und Geburtsdatum stimmen "
        "überein."
    )

    print(
        "Testpatient wurde nicht gelöscht: "
        f"Patient/{patient_id}"
    )
