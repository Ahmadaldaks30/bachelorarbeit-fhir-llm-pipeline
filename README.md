# Informationsextraktion aus Freitexten und HL7-FHIR-Mapping

Dieses Repository enthält den Code zu meiner Bachelorarbeit. Die Anwendung liest unstrukturierte Texte aus, extrahiert die wichtigsten Daten in ein einheitliches JSON-Format und wandelt sie anschließend in ein **HL7-FHIR-R4-Bundle** um. Zum Schluss wird das Ergebnis automatisch gegen einen FHIR-Testserver validiert.

In dem Projekt vergleiche ich zwei unterschiedliche Ansätze miteinander:
1. **LLM-basiert:** Lokale Sprachmodelle (über Ollama, z. B. Mistral oder Llama), die über ein festes Prompt-Template gesteuert werden.
2. **Regelbasiert:** Klassische Mustererkennung mit regulären Ausdrücken (`re`) inklusive satzweiser Kontextprüfung.

---

## Aufbau des Projekts

```text
bachelorarbeit-fhir-llm-pipeline/
├── main.py                  # Startpunkt: verarbeitet alle Dateien aus input_texts/
├── prompts/                 # Prompt-Vorlage für die strukturierte JSON-Ausgabe
├── services/
│   ├── pipeline.py          # Steuert den Gesamtablauf und speichert die Ergebnisse
│   ├── llm_extractor.py     # Anbindung an Ollama, JSON-Parsing und Normalisierung
│   ├── rule_based_extractor.py # Regelbasierte Extraktion über reguläre Ausdrücke
│   ├── context_checker.py   # Prüft im Satz auf Verneinung oder Unsicherheit
│   ├── fhir_mapper.py       # Baut aus den extrahierten Daten ein HL7-FHIR-Bundle
│   ├── fhir_validator.py    # Prüft das Bundle über /Bundle/$validate
│   └── fhir_server.py       # Testet POST und GET der Patient-Ressource auf dem Server
├── input_texts/             # Eingabedateien für den Durchlauf
├── synthetic_cases/         # 15 synthetische Testfälle ohne reale Personendaten
└── outputs/                 # Erzeugte JSON- und FHIR-Dateien (nach Methode sortiert)
