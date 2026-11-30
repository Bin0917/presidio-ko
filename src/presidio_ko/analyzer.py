import logging

import regex
from presidio_analyzer import AnalyzerEngine, Pattern, RecognizerRegistry
from presidio_analyzer.nlp_engine import NlpEngine, NlpEngineProvider
from presidio_analyzer.predefined_recognizers import (
    CreditCardRecognizer,
    EmailRecognizer,
)
from presidio_analyzer.predefined_recognizers.country_specific.korea import (
    KrBrnRecognizer,
    KrFrnRecognizer,
    KrPassportRecognizer,
    KrRrnRecognizer,
)

from ._common import DASH, END, FULL_WIDTH, START
from .korean_context_enhancer import KoreanContextAwareEnhancer
from .kr_driver_license_recognizer import KrDriverLicenseRecognizer
from .kr_phone_recognizer import JOINED_PATTERNS, KrPhoneRecognizer

_REPLACED = ["PhoneRecognizer", "SpacyRecognizer", "EmailRecognizer"]
_RRN_CONTEXT = KrRrnRecognizer.CONTEXT + [
    "주민등록번호",
    "주민번호",
    "신분증",
    "본인인증",
]
_ISSUER = r"(?<!\d)(?=4|5[1-5]|3[4-7]|6)"
_UPSTREAM_CARDS = [
    (p, p.regex.removeprefix(r"\b").removesuffix(r"\b"))
    for p in CreditCardRecognizer.PATTERNS
]
_CARD_PATTERNS = [
    Pattern(p.name, START + card + END, p.score) for p, card in _UPSTREAM_CARDS
] + [
    Pattern(f"{p.name} (issuer)", _ISSUER + card + r"(?!\d)", p.score)
    for p, card in _UPSTREAM_CARDS
]


_EMAIL_LOCAL = r"[!#$%&'*+\-/=?^_`{|}~\w]"
_EMAIL_PATTERNS = [
    Pattern(
        "Email (Medium)",
        rf"\b(({_EMAIL_LOCAL}|{_EMAIL_LOCAL}[!#$%&'*+\-/=?^_`{{|}}~\.\w]*{_EMAIL_LOCAL})"
        r"[@](?>\w+(?:-+\w+)*)(?:\.(?>\w+(?:-+\w+)*))*\."
        r"(?:[A-Za-z0-9]+(?:-+[A-Za-z0-9]+)*(?=[^\x00-\x7F])|\w+(?:-+\w+)*\b))",
        0.5,
    )
]


class _EmailRecognizer(EmailRecognizer):
    def validate_result(self, pattern_text):
        return super().validate_result(pattern_text.rpartition("@")[2])


class _CardRecognizer(CreditCardRecognizer):
    _PHONE = KrPhoneRecognizer(patterns=JOINED_PATTERNS)

    def analyze(self, text, entities, nlp_artifacts=None, regex_flags=None):
        cards = super().analyze(text, entities, nlp_artifacts, regex_flags)
        phones = self._PHONE.analyze(text, ["KR_PHONE"])
        if phones:
            blanked = list(text)
            for p in phones:
                blanked[p.start : p.end] = "x" * (p.end - p.start)
            found = super().analyze(
                "".join(blanked), entities, nlp_artifacts, regex_flags
            )
            covered = {i for r in found + phones for i in range(r.start, r.end)}
            cards = found + [
                card
                for card in cards
                if any(
                    text[i].isdigit() and i not in covered
                    for i in range(card.start, card.end)
                )
            ]
        return cards + self._hidden_cards(text, cards, phones, entities, regex_flags)

    def _hidden_cards(self, text, cards, phones, entities, regex_flags):
        taken = bytearray(len(text))
        for r in cards:
            taken[r.start : r.end] = b"\x01" * (r.end - r.start)
        phone_at = [-1] * len(text)
        for i, p in enumerate(phones):
            phone_at[p.start : p.end] = [i] * (p.end - p.start)
        hidden = []
        for pattern in self.patterns:
            for match in regex.finditer(pattern.regex, text, overlapped=True):
                start, end = match.span()
                digits = [i for i in range(start, end) if text[i].isdigit()]
                if all(taken[i] for i in digits):
                    continue
                crosses = any(
                    phones[i].start < start or end < phones[i].end
                    for i in set(phone_at[start:end]) - {-1}
                )
                if crosses and all(taken[i] or phone_at[i] != -1 for i in digits):
                    continue
                if not self.validate_result(match.group()):
                    continue
                for result in super().analyze(
                    text[start:end], entities, None, regex_flags
                ):
                    if (result.start, result.end) == (0, end - start):
                        result.start, result.end = start, end
                        hidden.append(result)
                        taken[start:end] = b"\x01" * (end - start)
        return hidden


class _JoinedPhoneRecognizer(KrPhoneRecognizer):
    PATTERNS = JOINED_PATTERNS

    def __init__(self, neighbours):
        super().__init__(name="KrJoinedPhoneRecognizer")
        self._neighbours = neighbours

    def analyze(self, text, entities, nlp_artifacts=None, regex_flags=None):
        phones = super().analyze(text, entities, nlp_artifacts, regex_flags)
        text = text.translate(FULL_WIDTH)
        values = phones + [
            r for n in self._neighbours for r in n.analyze(text, n.supported_entities)
        ]
        starts = {r.start for r in values}
        ends = {r.end for r in values}
        joined = []
        for p in phones:
            sides = [
                identified
                for at, identified in (
                    (p.start - 1, p.start - 1 in ends),
                    (p.end, p.end + 1 in starts),
                )
                if _dash_between_digits(text, at)
            ]
            if any(sides):
                joined.append(p)
        return joined


def _dash_between_digits(text, at):
    return (
        0 < at < len(text) - 1
        and text[at - 1].isdigit()
        and text[at + 1].isdigit()
        and regex.fullmatch(DASH, text[at]) is not None
    )


class _KoreanAnalyzerEngine(AnalyzerEngine):
    def analyze(self, text, *args, **kwargs):
        return super().analyze(text.translate(FULL_WIDTH), *args, **kwargs)


def create_korean_analyzer(
    model_name: str = "ko_core_news_sm", nlp_engine: NlpEngine | None = None
) -> AnalyzerEngine:
    from . import KOREAN_RECOGNIZERS

    if nlp_engine is None:
        nlp_engine = NlpEngineProvider(
            nlp_configuration={
                "nlp_engine_name": "spacy",
                "models": [{"lang_code": "ko", "model_name": model_name}],
                "ner_model_configuration": {
                    "model_to_presidio_entity_mapping": {"PS": "PERSON"},
                    "labels_to_ignore": ["LC", "OG", "DT", "QT", "TI"],
                },
            }
        ).create_engine()

    registry = RecognizerRegistry(supported_languages=["ko"])
    logger = logging.getLogger("presidio-analyzer")
    level = logger.level
    logger.setLevel(logging.ERROR)
    try:
        registry.load_predefined_recognizers(languages=["ko"], nlp_engine=nlp_engine)
    finally:
        logger.setLevel(level)
    for name in _REPLACED:
        registry.remove_recognizer(name, "ko")
    rrn = KrRrnRecognizer(context=_RRN_CONTEXT)
    frn = KrFrnRecognizer()
    card = _CardRecognizer(
        patterns=_CARD_PATTERNS,
        supported_language="ko",
        name="CreditCardRecognizer",
    )
    upstream = [
        rrn,
        frn,
        KrBrnRecognizer(),
        KrPassportRecognizer(supported_language="ko"),
        KrDriverLicenseRecognizer(),
        card,
        _JoinedPhoneRecognizer([card, rrn, frn]),
        _EmailRecognizer(
            patterns=_EMAIL_PATTERNS, supported_language="ko", name="EmailRecognizer"
        ),
    ]
    for recognizer in upstream + KOREAN_RECOGNIZERS:
        registry.add_recognizer(recognizer)
    return _KoreanAnalyzerEngine(
        registry=registry,
        nlp_engine=nlp_engine,
        supported_languages=["ko"],
        context_aware_enhancer=KoreanContextAwareEnhancer(),
    )
