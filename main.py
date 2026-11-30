from pathlib import Path

from services.pipeline import process_medical_text


INPUT_FOLDER = Path("input_texts")

METHOD = "rule_based"
MODEL_NAME = "None"

# Mistral:
# METHOD = "mistral"
# MODEL_NAME = "mistral:latest"

# Regelbasiertes Verfahren:
# METHOD = "rule_based"
# MODEL_NAME = None

def main() -> None:
    for input_file in sorted(
        INPUT_FOLDER.glob("*.txt")
    ):
        print(f"\nVerarbeite: {input_file.name}")

        try:
            extracted_path, fhir_path = process_medical_text(
                input_file=input_file,
                method=METHOD,
                model_name=MODEL_NAME,
            )

            print(
                f"Extraktion gespeichert: {extracted_path}"
            )

            print(
                f"FHIR gespeichert: {fhir_path}"
            )

        except Exception as error:
            print(
                f"Fehler bei {input_file.name}: {error}"
            )


if __name__ == "__main__":
    main() 