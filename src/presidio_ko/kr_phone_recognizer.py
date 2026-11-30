from presidio_analyzer import Pattern

from ._common import DASH, END, START, KoreanPatternRecognizer

_GAP = r"[\t\p{Zs}]"
_SEP = rf"(?:{_GAP}*(?:{DASH}|[.·ㆍ・]){_GAP}*|{_GAP}+)"
_TRUNK = rf"(?:0|(?:\+82|\(\+82\)){_SEP}?(?:\(0\){_GAP}*|0)?)"
_MOBILE = r"1[016789]"
_AREA = r"(?:2|3[1-3]|4[1-4]|5[1-5]|6[1-4]|70|50[2-8])"
_LOCAL = rf"\d{{3,4}}{_SEP}\d{{4}}"
_PAREN_CLOSE = rf"\){_GAP}*(?:{DASH}{_GAP}*)?"


def _patterns(start: str, end: str) -> list[Pattern]:
    paren = rf"(?:\(|{start}(?<!\())0"
    return [
        Pattern(
            "KR Mobile Phone",
            start
            + _TRUNK
            + _MOBILE
            + rf"(?:{_SEP}\d{{3,4}}{_SEP}?|\d{{3,4}}{_SEP})\d{{4}}"
            + end,
            0.5,
        ),
        Pattern(
            "KR Mobile Phone (no separator)",
            start + r"(?<![A-Za-z])" + _TRUNK + _MOBILE + r"\d{7,8}" + end,
            0.5,
        ),
        Pattern(
            "KR Mobile Phone (parenthesized)",
            paren + _MOBILE + _PAREN_CLOSE + _LOCAL + end,
            0.5,
        ),
        Pattern(
            "KR Landline Phone",
            start + _TRUNK + _AREA + _SEP + _LOCAL + end,
            0.4,
        ),
        Pattern(
            "KR Landline Phone (parenthesized)",
            paren + _AREA + _PAREN_CLOSE + _LOCAL + end,
            0.4,
        ),
    ]


JOINED_PATTERNS = _patterns(r"(?<!\d)", r"(?!\d)")


class KrPhoneRecognizer(KoreanPatternRecognizer):
    ENTITY = "KR_PHONE"
    PATTERNS = _patterns(START, END)

    CONTEXT = [
        "전화",
        "연락처",
        "휴대폰",
        "핸드폰",
        "팩스",
        "안심번호",
        "phone",
        "mobile",
        "tel",
        "hp",
        "fax",
    ]
