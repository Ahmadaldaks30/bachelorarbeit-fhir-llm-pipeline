import json
from pathlib import Path
from typing import Any

from services.fhir_mapper import create_bundle
from services.fhir_server import test_patient_on_server
from services.fhir_validator import validate_bundle
from services.llm_extractor import extract_information_with_llm
from services.rule_based_extractor import extract_information


PROJECT_ROOT = Path(__file__).resolve().parent.parent
OUTPUT_ROOT = PROJECT_ROOT / "outputs"


def save_json(
    data: dict[str, Any],
    output_path: Path,
) -> None:
    """
    Speichert ein Dictionary als formatierte JSON-Datei.
    """

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with output_path.open(
        "w",
        encoding="utf-8",
    ) as file:
        json.dump(
            data,
            file,
            indent=2,
            ensure_ascii=False,
        )


def extract_medical_information(
    text: str,
    method: str,
    model_name: str | None = None,
) -> dict[str, Any]:
    

    if method == "rule_based":
        return extract_information(text)

    if method in {"llama", "mistral"}:
        if model_name is None:
            raise ValueError(
                f"Für die Methode '{method}' wurde "
                "kein Modellname angegeben."
            )

        return extract_information_with_llm(
            text=text,
            model_name=model_name,
        )

    raise ValueError(
        f"Unbekannte Extraktionsmethode: {method}"
    )


def process_medical_text(
    input_file: Path,
    method: str,
    model_name: str | None = None,
) -> tuple[Path, Path]:
   

    if not input_file.exists():
        raise FileNotFoundError(
            f"Die Eingabedatei wurde nicht gefunden: "
            f"{input_file}"
        )

    text = input_file.read_text(
        encoding="utf-8"
    )

    if not text.strip():
        raise ValueError(
            f"Die Datei '{input_file.name}' ist leer."
        )

    extracted_information = extract_medical_information(
        text=text,
        method=method,
        model_name=model_name,
    )

    output_folder = OUTPUT_ROOT / method

    extracted_output_path = (
        output_folder
        / f"{input_file.stem}_extracted.json"
    )

    save_json(
        data=extracted_information,
        output_path=extracted_output_path,
    )

    fhir_bundle = create_bundle(
        extracted_information
    )

    fhir_output_path = (
        output_folder
        / f"{input_file.stem}_fhir.json"
    )

    save_json(
        data=fhir_bundle,
        output_path=fhir_output_path,
    )

    print("\nFHIR-Validierung:")

    try:
        validate_bundle(
            fhir_bundle
        )

    except Exception as error:
        print(
            "FHIR-Validierung konnte nicht durchgeführt "
            f"werden: {error}"
        )

    print("\nFHIR-Server-Test:")

    try:
        test_patient_on_server(
            fhir_bundle
        )

    except Exception as error:
        print(
            "FHIR-Server-Test konnte nicht durchgeführt "
            f"werden: {error}"
        )

    return (
        extracted_output_path,
        fhir_output_path,
    )