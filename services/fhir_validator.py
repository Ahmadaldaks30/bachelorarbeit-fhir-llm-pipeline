import requests


def validate_bundle(bundle):
    url = "https://hapi.fhir.org/baseR4/Bundle/$validate"

    response = requests.post(
        url,
        json=bundle,
        headers={
            "Content-Type": "application/fhir+json"
        },
        timeout=30
    )

    print("Validierung Status Code:")
    print(response.status_code)

    print("Validierung Antwort:")
    print(response.text)

    return response.status_code