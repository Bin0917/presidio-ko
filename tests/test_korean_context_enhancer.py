import time

import pytest
import spacy
from presidio_analyzer import AnalyzerEngine, Pattern, PatternRecognizer
from presidio_analyzer.context_aware_enhancers import LemmaContextAwareEnhancer
from presidio_analyzer.nlp_engine import NlpArtifacts
from presidio_analyzer.predefined_recognizers.country_specific.korea import (
    KrFrnRecognizer,
    KrRrnRecognizer,
)

from presidio_ko import KoreanContextAwareEnhancer, KrPhoneRecognizer
from presidio_ko.korean_context_enhancer import _TokenStarts

PROPOSED_RRN_CONTEXT = KrRrnRecognizer.CONTEXT + [
    "주민등록번호",
    "주민번호",
    "신분증",
    "본인인증",
]


def build_analyzer(nlp_engine, enhancer):
    analyzer = AnalyzerEngine(
        nlp_engine=nlp_engine,
        supported_languages=["ko"],
        context_aware_enhancer=enhancer,
    )
    analyzer.registry.add_recognizer(KrFrnRecognizer())
    analyzer.registry.add_recognizer(KrRrnRecognizer(context=PROPOSED_RRN_CONTEXT))
    return analyzer


def score(analyzer, text, entity):
    [result] = analyzer.analyze(text=text, language="ko", entities=[entity])
    return result.score


@pytest.mark.parametrize(
    "text, bare, entity",
    [
        ("외국인등록번호는 900101-5234567", "900101-5234567", "KR_FRN"),
        ("주민등록번호는 900101-1234567", "900101-1234567", "KR_RRN"),
        ("주민번호 900101-1234567", "900101-1234567", "KR_RRN"),
        ("신분증 번호 900101-1234567", "900101-1234567", "KR_RRN"),
    ],
)
def test_boosts_upstream_korean_recognizers(nlp_engine, text, bare, entity):
    analyzer = build_analyzer(nlp_engine, KoreanContextAwareEnhancer())
    assert score(analyzer, text, entity) > score(analyzer, bare, entity)


def test_does_not_modify_callers_nlp_artifacts(nlp_engine):
    text = "주민등록번호는 900101-1234567"
    artifacts = nlp_engine.process_text(text, "ko")
    lemmas, keywords = list(artifacts.lemmas), list(artifacts.keywords)

    build_analyzer(nlp_engine, KoreanContextAwareEnhancer()).analyze(
        text=text, language="ko", nlp_artifacts=artifacts
    )

    assert (artifacts.lemmas, artifacts.keywords) == (lemmas, keywords)


def test_uses_configured_similarity_factor(nlp_engine):
    enhancer = KoreanContextAwareEnhancer(context_similarity_factor=0.1)
    analyzer = build_analyzer(nlp_engine, enhancer)
    text = "외국인등록번호는 900101-5234567"
    assert score(analyzer, text, "KR_FRN") == pytest.approx(0.6)


def test_keeps_lemma_matching_for_non_korean_text():
    doc = spacy.blank("en")("credit cards 4111111111111111")
    lemmas = ["credit", "card", "4111111111111111"]
    artifacts = NlpArtifacts(
        entities=[],
        tokens=doc,
        tokens_indices=[token.idx for token in doc],
        lemmas=lemmas,
        nlp_engine=None,
        language="en",
    )
    artifacts.keywords = lemmas
    recognizer = PatternRecognizer(
        supported_entity="CARD",
        patterns=[Pattern("card", r"\d{16}", 0.5)],
        context=["card"],
    )
    [raw] = recognizer.analyze(doc.text, ["CARD"])

    enhancer = KoreanContextAwareEnhancer(context_matching_mode="whole_word")
    [result] = enhancer.enhance_using_context(doc.text, [raw], artifacts, [recognizer])

    assert result.score > raw.score


def test_many_results_are_enhanced_quickly(nlp_engine):
    text = "연락처 010-1234-5678 " * 2000
    artifacts = nlp_engine.process_text(text, "ko")
    recognizer = KrPhoneRecognizer()
    raw = recognizer.analyze(text, ["KR_PHONE"], artifacts)
    start = time.perf_counter()
    results = KoreanContextAwareEnhancer().enhance_using_context(
        text, raw, artifacts, [recognizer]
    )
    assert time.perf_counter() - start < 1
    assert len(results) == 2000 and all(r.score > 0.5 for r in results)


@pytest.mark.parametrize(
    "text",
    [
        "연락처는 010-1234-5678이고 계좌는 110-123-456789입니다.",
        "  주민번호:900101-1234567\n\n전화 (02) 123-4567, 메일 a@b.com  ",
        "Tel. 031.123.4567 / HP 010 2345 6789 / 끝",
    ],
)
def test_finds_the_same_token_as_the_upstream_enhancer(nlp_engine, text):
    artifacts = nlp_engine.process_text(text, "ko")
    tokens, starts = artifacts.tokens, artifacts.tokens_indices
    last = starts[-1] + len(tokens[-1])
    ours = [
        KoreanContextAwareEnhancer()._find_index_of_match_token(
            "x", start, tokens, _TokenStarts(starts, tokens)
        )
        for start in range(last)
    ]
    upstream = [
        LemmaContextAwareEnhancer._find_index_of_match_token("x", start, tokens, starts)
        for start in range(last)
    ]
    assert ours == upstream
