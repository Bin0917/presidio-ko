import time

import pytest

from presidio_ko import (
    KrAddressRecognizer,
    KrBankAccountRecognizer,
    KrHealthInsuranceRecognizer,
    KrPersonRecognizer,
    KrPhoneRecognizer,
    KrVehiclePlateRecognizer,
    create_korean_analyzer,
)
from presidio_ko.kr_driver_license_recognizer import KrDriverLicenseRecognizer

N = 50_000
HOSTILE = {
    "hangul": "가" * N,
    "hangul_space": "가 " * (N // 2),
    "sigungu": "가시 " * (N // 3),
    "sigungu_nospace": "가구" * (N // 2),
    "eupmyeon": "가면 " * (N // 3),
    "sido_eupmyeon": "서울 " + "가읍" * (N // 2),
    "sejong_eupmyeon": "세종 " + "가읍" * (N // 2),
    "sejong_eupmyeon_space": "세종시 " + "가면 " * (N // 3),
    "road_without_number": "서울 강남구 " + "가로" * (N // 2),
    "ro_space": "로 " * (N // 2),
    "detail": "서울 강남구 테헤란로 1" + ", 1동" * (N // 4) + "x",
    "detail_space": "서울 강남구 테헤란로 1" + " 1동" * (N // 3) + "1",
    "comma_unit_dashes": "서울 강남구 테헤란로 1, 1-1" + "-1" * (N // 2),
    "comma_unit_digits": "서울 강남구 테헤란로 1, 1-" + "1" * N,
    "building_words": "서울 강남구 테헤란로 1" + " 가1" * (N // 3) + "x",
    "building_long_word": "서울 강남구 테헤란로 1 " + "가" * N + "서",
    "building_particles": "서울 강남구 테헤란로 1" + " 가서" * (N // 3) + " 1호",
    "building_digits": "서울 강남구 테헤란로 1 " + "1 " * (N // 2) + "x",
    "digits": "1" * N,
    "digits_dash": "1-" * (N // 2),
    "digits_space": "1 " * (N // 2),
    "spaces": " " * N,
    "account_label_spaces": "계좌" + " " * N + "x",
    "account_label_digits": "계좌 " + "123 " * (N // 4),
    "account_label_repeat": "계좌" * (N // 2),
    "depositor": "예금주 " + "가" * N,
    "insurance_label_spaces": "건강보험증번호" + " " * N,
    "insurance_label_repeat": "건강보험증번호 " * (N // 8),
    "plate": "1가 " * (N // 3),
    "seoul": "서울 " * (N // 3),
    "paren": "서울 강남구 테헤란로 1" + "(" * N,
    "bank_prefix_spaces": "메모" + " " * N + "끝 국민 123456-78-901234",
    "bank_prefix_repeat": "국민 " * (N // 3) + "1",
    "person_label_spaces": "성명" + " " * N + "x",
    "person_label_repeat": "성명 " * (N // 3),
    "person_name_label_repeat": "대표 이사 주문자명 " * (N // 10),
    "person_label_colons": "성명" + ":" * N,
    "person_subject_repeat": "성명이 " * (N // 4),
    "license_groups": "면허 " + "11 " * (N // 3),
    "license_dashes": "면허 " + "1-" * (N // 2),
    "license_mixed": "면허 " + "11-11 " * (N // 6),
    "card_after_group": "1234 567 4111 1111 1111 1111 " * (N // 29),
    "card_issuer_dashes": "4111-1111-1111-1111-" * (N // 20),
    "card_issuer_groups": "4111-" * (N // 5),
    "phone_dashes": "010-1234-5678-" * (N // 14),
    "card_hangul": "4111 1111 1111 1111로" * (N // 20),
    "phone_card_dashes": "02-123-4567-4111-1111-1111-1111-" * (N // 32),
    "email_local_dots": "a." * (N // 2),
    "email_local_symbols": "a!" * (N // 2),
    "email_ats": "a@" * (N // 2),
    "email_domain_dots": "a@" + "a." * (N // 2),
    "email_domain_dashes": "a@a" + "-a" * (N // 2),
    "email_hangul_mix": "a가" * (N // 2),
    "email_hangul_domain": "a@a.a" + "가a" * (N // 2),
    "email_glued": "kim@mail.net입니다" * (N // 15),
}
RECOGNIZERS = [
    KrAddressRecognizer(),
    KrBankAccountRecognizer(),
    KrHealthInsuranceRecognizer(),
    KrPersonRecognizer(),
    KrPhoneRecognizer(),
    KrVehiclePlateRecognizer(),
    KrDriverLicenseRecognizer(),
    *[
        r
        for r in create_korean_analyzer().registry.recognizers
        if r.name
        in ("CreditCardRecognizer", "KrJoinedPhoneRecognizer", "EmailRecognizer")
    ],
]


@pytest.mark.parametrize("recognizer", RECOGNIZERS, ids=lambda r: type(r).__name__)
@pytest.mark.parametrize("text", HOSTILE.values(), ids=HOSTILE.keys())
def test_hostile_input_is_analyzed_quickly(recognizer, text):
    start = time.perf_counter()
    recognizer.analyze(text, recognizer.supported_entities)
    assert time.perf_counter() - start < 1
