import re


NEGATION_TERMS = [
    "kein",
    "keine",
    "keinen",
    "keinem",
    "keiner",
    "ohne hinweis auf",
    "ausgeschlossen",
    "nicht nachweisbar",
    "kein hinweis auf",
]

UNCERTAINTY_TERMS = [
    "verdacht auf",
    "v. a.",
    "möglicherweise",
    "unklar",
    "differentialdiagnostisch",
]


def get_sentence_containing_match(
    text: str,
    matched_pattern: str,
) -> str:
    """
    Ermittelt den Satz, in dem der erkannte Begriff vorkommt.
    """

    if not text or not matched_pattern:
        return ""

    sentences = re.split(
        r"(?<=[.!?])\s+|\n+",
        text,
    )

    normalized_pattern = matched_pattern.casefold()

    for sentence in sentences:
        if normalized_pattern in sentence.casefold():
            return sentence.strip()

    return ""


def check_context(
    text: str,
    matched_pattern: str,
) -> str:
    """
    Prüft den Kontext eines erkannten medizinischen Begriffs.

    Die Prüfung erfolgt nur innerhalb des Satzes,
    in dem der Begriff vorkommt.

    Returns:
        "confirmed", "negated" oder "uncertain"
    """

    sentence = get_sentence_containing_match(
        text=text,
        matched_pattern=matched_pattern,
    )

    if not sentence:
        return "confirmed"

    normalized_sentence = sentence.casefold()

    for term in NEGATION_TERMS:
        if term in normalized_sentence:
            return "negated"

    for term in UNCERTAINTY_TERMS:
        if term in normalized_sentence:
            return "uncertain"

    return "confirmed"