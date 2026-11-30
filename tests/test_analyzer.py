import logging
import random

import pytest
from presidio_analyzer.predefined_recognizers import EmailRecognizer

from presidio_ko import create_korean_analyzer


def found(analyzer, text, **kwargs):
    results = analyzer.analyze(text=text, language="ko", **kwargs)
    return {(r.entity_type, text[r.start : r.end]) for r in results}


def test_phone_is_reported_once_as_kr_phone(korean_analyzer):
    text = "연락처는 010-1234-5678 입니다"
    assert found(korean_analyzer, text) == {("KR_PHONE", "010-1234-5678")}


def test_detects_card_passport_and_license(korean_analyzer):
    text = "카드 4111-1111-1111-1111 여권번호 M123A4567 운전면허 11-17-123456-21"
    assert found(korean_analyzer, text) >= {
        ("CREDIT_CARD", "4111-1111-1111-1111"),
        ("KR_PASSPORT", "M123A4567"),
        ("KR_DRIVER_LICENSE", "11-17-123456-21"),
    }


@pytest.mark.parametrize(
    "text",
    ["연락처 010-1234-5678 010-2345-6789", "연락처 010 1234 5678 010 2345 6789"],
)
def test_two_phone_numbers_are_not_a_card_number(korean_analyzer, text):
    assert found(korean_analyzer, text) == {
        ("KR_PHONE", text[4:17]),
        ("KR_PHONE", text[18:]),
    }


@pytest.mark.parametrize(
    ("first", "second"),
    [
        ("4111111111111111", "5500000000000004"),
        ("4111 1111 1111 1111", "5500 0000 0000 0004"),
    ],
)
def test_cards_next_to_each_other_are_both_found(korean_analyzer, first, second):
    cards = found(korean_analyzer, f"카드 {first} {second}")
    assert {v for e, v in cards if e == "CREDIT_CARD"} == {first, second}


def test_detects_rrn_and_bank_account(korean_analyzer):
    text = "주민등록번호는 900101-1234567 계좌는 110-123-456789"
    assert found(korean_analyzer, text) >= {
        ("KR_RRN", "900101-1234567"),
        ("KR_BANK_ACCOUNT", "110-123-456789"),
    }


def test_creating_the_analyzer_logs_no_warnings(caplog):
    create_korean_analyzer()
    assert not [r for r in caplog.records if r.levelname == "WARNING"]


def test_creating_the_analyzer_leaves_the_logger_level_alone():
    logger = logging.getLogger("presidio-analyzer")
    before = logger.getEffectiveLevel()
    create_korean_analyzer()
    create_korean_analyzer()
    assert logger.isEnabledFor(logging.WARNING)
    assert logger.getEffectiveLevel() == before


@pytest.mark.parametrize("label", ["주민번호", "주민등록번호", "신분증", "본인인증"])
def test_korean_rrn_labels_raise_the_score(korean_analyzer, label):
    text = f"{label} 900101-1234567"
    (result,) = [
        r
        for r in korean_analyzer.analyze(text=text, language="ko")
        if r.entity_type == "KR_RRN"
    ]
    assert result.score >= 0.85


@pytest.mark.parametrize(
    ("text", "entity", "value"),
    [
        (
            "주민번호 ９００１０１-１２３４５６８",
            "KR_RRN",
            "９００１０１-１２３４５６８",
        ),
        (
            "카드 ４１１１-１１１１-１１１１-１１１１",
            "CREDIT_CARD",
            "４１１１-１１１１-１１１１-１１１１",
        ),
        ("여권번호 Ｍ１２３Ａ４５６７", "KR_PASSPORT", "Ｍ１２３Ａ４５６７"),
        (
            "운전면허 １１-１７-１２３４５６-２１",
            "KR_DRIVER_LICENSE",
            "１１-１７-１２３４５６-２１",
        ),
        ("사업자 ２２０－８１－６２５１７", "KR_BRN", "２２０－８１－６２５１７"),
        ("연락처 ０１０．１２３４．５６７８", "KR_PHONE", "０１０．１２３４．５６７８"),
        (
            "메일 ｈｏｎｇ＠ｅｘａｍｐｌｅ．ｃｏｍ",
            "EMAIL_ADDRESS",
            "ｈｏｎｇ＠ｅｘａｍｐｌｅ．ｃｏｍ",
        ),
    ],
)
def test_full_width_characters_are_detected_at_their_original_place(
    korean_analyzer, text, entity, value
):
    assert (entity, value) in found(korean_analyzer, text)


@pytest.mark.parametrize(
    "text",
    ["전화 02 123 4567 3577 5180 8602 6315", "전화 02 123 4567 6011 9799 3811 9103"],
)
def test_card_after_a_phone_is_found_when_a_candidate_crosses_the_phone(
    korean_analyzer, text
):
    assert found(korean_analyzer, text) >= {
        ("KR_PHONE", "02 123 4567"),
        ("CREDIT_CARD", text[15:]),
    }


def test_card_right_after_a_mobile_prefix_is_found(korean_analyzer):
    text = "연락처 010 4111 1111 1111 1111"
    assert ("CREDIT_CARD", "4111 1111 1111 1111") in found(korean_analyzer, text)


def luhn_card(rng):
    body = "4" + "".join(rng.choice("0123456789") for _ in range(14))
    total = 0
    for i, d in enumerate(reversed(body)):
        n = int(d) * (2 if i % 2 == 0 else 1)
        total += n - 9 if n > 9 else n
    return body + str((10 - total % 10) % 10)


@pytest.mark.parametrize("seed", range(40))
def test_spaced_card_after_a_spaced_phone_is_found_whole(korean_analyzer, seed):
    rng = random.Random(seed)
    card = luhn_card(rng)
    phone = rng.choice(["02 1234 5678", "02 123 4567", "010 1234 5678"])
    spaced = " ".join(card[i : i + 4] for i in range(0, 16, 4))
    text = f"전화 {phone} {spaced}"
    assert found(korean_analyzer, text) >= {
        ("KR_PHONE", phone),
        ("CREDIT_CARD", spaced),
    }


def test_card_after_a_phone_without_a_luhn_crossing_is_found(korean_analyzer):
    text = "전화 02 1234 5678 4854 2143 0443 2442"
    assert ("CREDIT_CARD", "4854 2143 0443 2442") in found(korean_analyzer, text)


@pytest.mark.parametrize(
    "prefix", ["x 1234 567", "010 1234 567", "주문 12 345", "1234-567", "9999 999"]
)
def test_card_is_found_when_a_number_group_runs_into_it(korean_analyzer, prefix):
    text = f"{prefix} 4111 1111 1111 1111"
    assert ("CREDIT_CARD", "4111 1111 1111 1111") in found(korean_analyzer, text)


def test_candidate_between_a_card_and_a_phone_is_not_a_card(korean_analyzer):
    text = "4111 1111 1111 1111 010 1234 5678"
    assert found(korean_analyzer, text) == {
        ("CREDIT_CARD", "4111 1111 1111 1111"),
        ("KR_PHONE", "010 1234 5678"),
    }


@pytest.mark.parametrize(
    ("text", "card"),
    [
        ("5241 9707 8682 7099-010 4498 5070", "5241 9707 8682 7099"),
        ("010-1234-5678-4111-1111-1111-1111", "4111-1111-1111-1111"),
        ("4111-1111-1111-1111-2222", "4111-1111-1111-1111"),
        ("주문 12–4111 1111 1111 1111", "4111 1111 1111 1111"),
    ],
)
def test_issuer_card_joined_to_another_number_by_a_dash_is_found(
    korean_analyzer, text, card
):
    assert ("CREDIT_CARD", card) in found(korean_analyzer, text)


@pytest.mark.parametrize(
    "text",
    ["1234-5678-9012-3452-77", "77-3000-0000-0000-0004", "문서 12-010-1234-5678"],
)
def test_number_without_an_issuer_prefix_joined_by_a_dash_is_not_a_card(
    korean_analyzer, text
):
    assert not {e for e, _ in found(korean_analyzer, text)} & {"CREDIT_CARD"}


@pytest.mark.parametrize(
    ("text", "phones"),
    [
        ("010-1234-5678-4111-1111-1111-1111", ["010-1234-5678"]),
        ("5241 9707 8682 7099-010 4498 5070", ["010 4498 5070"]),
        ("900101-1234568-010-1234-5678", ["010-1234-5678"]),
        ("010-1234-5678–900101-1234568", ["010-1234-5678"]),
        ("연락처 010-1234-5678-02-123-4567", ["010-1234-5678", "02-123-4567"]),
        ("4111-1111-1111-1111-010-1234-5678-12", ["010-1234-5678"]),
    ],
)
def test_phone_joined_by_a_dash_to_another_identified_value_is_found(
    korean_analyzer, text, phones
):
    assert found(korean_analyzer, text) >= {("KR_PHONE", p) for p in phones}


@pytest.mark.parametrize(
    "text",
    [
        "문서번호 12-010-1234-5678",
        "031-123-4567-89",
        "89-031-123-4567",
        "주문 12-010-1234-5678-34",
        "010-1234-5678-1234-5678",
    ],
)
def test_phone_joined_by_a_dash_to_an_unidentified_number_is_not_reported(
    korean_analyzer, text
):
    assert not {e for e, _ in found(korean_analyzer, text)} & {"KR_PHONE"}


@pytest.mark.parametrize(
    ("text", "card"),
    [
        ("카드 4111-1111-1111-1111로 결제", "4111-1111-1111-1111"),
        ("카드는4111 1111 1111 1111", "4111 1111 1111 1111"),
        ("번호 1234567890123452로", "1234567890123452"),
    ],
)
def test_card_next_to_hangul_is_found(korean_analyzer, text, card):
    assert ("CREDIT_CARD", card) in found(korean_analyzer, text)


def test_card_candidate_crossing_a_dash_joined_phone_is_not_a_card(korean_analyzer):
    text = "4832 6736 5181 7348-010-2350-2715"
    assert found(korean_analyzer, text) == {
        ("CREDIT_CARD", "4832 6736 5181 7348"),
        ("KR_PHONE", "010-2350-2715"),
    }


@pytest.mark.parametrize(
    ("text", "email"),
    [
        ("kim999@mail.net입니다", "kim999@mail.net"),
        ("문의 hong.gd@corp.co.kr로 주세요", "hong.gd@corp.co.kr"),
        ("이메일:lee_01@naver.com이고", "lee_01@naver.com"),
        ("连络 wang@example.cn邮箱", "wang@example.cn"),
        ("ｋｉｍ９９＠ｍａｉｌ．ｎｅｔ입니다", "ｋｉｍ９９＠ｍａｉｌ．ｎｅｔ"),
    ],
)
def test_email_next_to_hangul_or_cjk_is_found_whole(korean_analyzer, text, email):
    assert found(korean_analyzer, text, entities=["EMAIL_ADDRESS"]) == {
        ("EMAIL_ADDRESS", email)
    }


@pytest.mark.parametrize(
    ("text", "email"),
    [
        ("메일은kim@x.com", "메일은kim@x.com"),
        ("メールtanaka@example.jpまで", "メールtanaka@example.jp"),
    ],
)
def test_email_glued_to_a_word_before_it_takes_that_word(korean_analyzer, text, email):
    assert found(korean_analyzer, text, entities=["EMAIL_ADDRESS"]) == {
        ("EMAIL_ADDRESS", email)
    }


@pytest.mark.parametrize("email", ["홍길동@회사.kr", "kim@회사.kr", "user@도메인.한국"])
def test_email_with_a_hangul_address_is_still_found(korean_analyzer, email):
    text = f"메일 {email} 입니다"
    assert found(korean_analyzer, text, entities=["EMAIL_ADDRESS"]) == {
        ("EMAIL_ADDRESS", email)
    }


@pytest.mark.parametrize(
    "text",
    [
        "contact nguyen@example.com now",
        "a.b-c+d@sub.example.co.uk",
        "x@y.io, z@w.com",
        "mail: user_1@my-host.org.",
        "!foo@bar.com",
        "user@xn--80ak6aa92e.com",
        "bad@nodot",
        "first.last@example.com;second@example.org",
        "Ünïcode@exämple.de",
    ],
)
def test_email_without_hangul_or_cjk_is_found_as_upstream_finds_it(
    korean_analyzer, text
):
    upstream = EmailRecognizer(supported_language="ko").analyze(text, ["EMAIL_ADDRESS"])
    ours = korean_analyzer.analyze(text=text, language="ko", entities=["EMAIL_ADDRESS"])
    assert {(r.start, r.end) for r in ours} == {(r.start, r.end) for r in upstream}


@pytest.mark.parametrize(
    "email", ["a/b@c.com", "주문/kim99@corp.co.kr", "x/y.z@example.org"]
)
def test_email_with_a_slash_in_the_local_part_is_found(korean_analyzer, email):
    text = f"메일 {email} 입니다"
    assert found(korean_analyzer, text, entities=["EMAIL_ADDRESS"]) == {
        ("EMAIL_ADDRESS", email)
    }
