# presidio-ko

[![test](https://github.com/Bin0917/presidio-ko/actions/workflows/test.yml/badge.svg)](https://github.com/Bin0917/presidio-ko/actions/workflows/test.yml)

presidio-ko extends [Microsoft Presidio](https://github.com/microsoft/presidio) to find Korean
personal data its defaults miss, mask it the Korean way (separators kept, only letters and digits
starred), and replace it with reversible placeholders before text reaches an LLM. It adds Korean
recognizers (resident registration, phone, bank account, address, card, email and more), Korean-style
masking, and a pseudonymizer that restores the original from an LLM reply.

```bash
pip install presidio-ko
python -m spacy download ko_core_news_sm
```

The rest of this guide is in Korean. See the quick start and the detected-PII table below for a
runnable example and the full entity list.

---

[Microsoft Presidio](https://github.com/microsoft/presidio)가 한국어 문서에서 놓치는 개인정보를 찾아
한국식으로 가리고, LLM에 보낼 때는 되돌릴 수 있는 자리표시자로 바꾸는 패키지입니다.

## Presidio 기본 설정과 비교

같은 문서를 두 방식으로 처리한 실제 출력입니다. `tests/test_readme.py`가 매번 다시 실행해 아래 내용과
같은지 확인합니다.

```text
예금주 김민수, 국민은행 123456-78-901234
연락처 010-1234-5678, 주민등록번호 900101-1234568
주소 서울 영등포구 영등포로3길 12, 101동 1001호
카드 4111-1111-1111-1111, 영수증은 kim999@mail.net으로 보내주세요.
```

**Presidio 기본 설정.** 한국어 spaCy 엔진을 넘긴 `AnalyzerEngine`과 `AnonymizerEngine`의 기본
operator입니다. 엔진을 넘기지 않은 `AnalyzerEngine()`은 `language="ko"`에서 `KeyError: 'ko'`로 실패합니다.

```text
예금주 김민수, 국민은행 123456-78-901234
연락처 010-1234-5678, 주민등록번호 900101-1234568
주소 서울 영등포구 영등포로3길 12, 101동 1001호
카드 4111-1111-1111-1111, 영수증은 kim999@<URL>으로 보내주세요.
```

이메일 도메인 하나만 `URL`로 바뀌었습니다. Presidio의 한국형 인식기는 기본 설정에서 꺼져 있습니다. 카드
인식기는 `ko`에 등록되지 않고, 전화번호 인식기의 기본 지역에는 한국이 없습니다. spaCy 인물 라벨 `PS`는
`PERSON`으로 연결되지 않고, 이메일은 `net`과 `으로` 사이에 `\b` 경계가 없어서 놓칩니다.

**presidio-ko.** `create_korean_analyzer()`로 분석하고 `korean_mask`로 가렸습니다.

```text
예금주 김*수, 국민은행 123456-**-****34
연락처 010-1234-****, 주민등록번호 900101-1******
주소 서울 영등포구 영등포로3길 **, ***동 ****호
카드 4111-11**-****-1111, 영수증은 ki****@mail.net으로 보내주세요.
```

`Pseudonymizer`로 바꾸면 LLM에는 자리표시자만 보내고, 응답에서 원문을 복원할 수 있습니다.

```text
예금주 [이름1], 국민은행 [계좌번호1]
연락처 [전화번호1], 주민등록번호 [주민등록번호1]
주소 [주소1]
카드 [카드번호1], 영수증은 [이메일1]으로 보내주세요.
```

## 설치

```bash
pip install presidio-ko
python -m spacy download ko_core_news_sm
```

`ko_core_news_sm`은 한국어 문장을 분석하는 spaCy 모델입니다.

## 빠른 시작

```python
from presidio_ko import Pseudonymizer, create_korean_analyzer, korean_mask

analyzer = create_korean_analyzer()
text = "예금주 김민수, 연락처 010-1234-5678, 서울 영등포구 영등포로3길 12, 101동 1001호"
results = analyzer.analyze(text=text, language="ko")

print(korean_mask(text, results))

pseudonymizer = Pseudonymizer()
print(pseudonymizer.pseudonymize(text, results))
print(pseudonymizer.restore("[이름1]님께 [전화번호1]로 연락드리겠습니다."))
```

출력:

```
예금주 김*수, 연락처 010-1234-****, 서울 영등포구 영등포로3길 **, ***동 ****호
예금주 [이름1], 연락처 [전화번호1], [주소1]
김민수님께 010-1234-5678로 연락드리겠습니다.
```

`Pseudonymizer`는 한 대화에 하나를 씁니다. 같은 원문은 같은 자리표시자를 받고, `restore`는 자신이 발급한
자리표시자만 원문으로 바꿉니다.

## 탐지하는 개인정보

| 엔티티 | 예 | 비고 |
|---|---|---|
| `PERSON` | `성명 홍길동` | 라벨 뒤나 spaCy 인물. 성씨 표로 거름 |
| `KR_ADDRESS` | `서울 영등포구 영등포로3길 12, 101동` | 시도나 `주소` 같은 라벨부터 동·호까지 |
| `KR_PHONE` | `010-1234-5678`, `+82 10-1234-5678` | 휴대폰·유선·안심번호 |
| `KR_BANK_ACCOUNT` | `국민은행 123456-78-901234` | 은행별 형식과 컨텍스트로 점수 |
| `KR_VEHICLE_PLATE` | `12가 3456`, `서울12가3456` | |
| `KR_HEALTH_INSURANCE` | `건강보험증번호 1-2345678901` | 라벨 뒤만 |
| `KR_RRN` `KR_FRN` `KR_BRN` | `900101-1234568` | Presidio 인식기를 켜서 등록. 체크섬 검증 |
| `KR_PASSPORT` `KR_DRIVER_LICENSE` | `여권번호 M12345678`, `11-23-456789-01` | Presidio 인식기를 켜서 등록 |
| `CREDIT_CARD` `EMAIL_ADDRESS` | `4111-1111-1111-1111로`, `kim@x.com으로` | 한글 조사가 붙어도 잡도록 패턴 보강 |

## 한국식 마스킹

개인정보보호위원회 권고와 ISMS-P 관행대로 구분자(대시·공백·점)는 두고 글자·숫자만 `*`로 바꿉니다.
`AnonymizerEngine.anonymize`에 규칙을 직접 넘기지 말고 `korean_mask`를 쓰세요. 엔진은 공백을 사이에 둔
같은 종류를 하나로 합쳐 앞 번호를 그대로 둡니다. 겹치는 결과 처리와 규칙 바꾸는 법은
[한국식 마스킹](https://github.com/Bin0917/presidio-ko/blob/main/docs/masking.md)에 있습니다.

| 엔티티 | 규칙 | 예 |
|---|---|---|
| `PERSON` | 첫째·셋째 글자만 표시 | 홍길동 → 홍\*동, 남궁민수 → 남\*민\* |
| `KR_PHONE` | 마지막 4자리 | 010-1234-5678 → 010-1234-\*\*\*\* |
| `KR_RRN` `KR_FRN` | 생년월일과 성별 1자리만 | 900101-1234567 → 900101-1\*\*\*\*\*\* |
| `KR_BANK_ACCOUNT` | 첫 묶음과 마지막 2자리만 | 110-123-456789 → 110-\*\*\*-\*\*\*\*89 |
| `KR_ADDRESS` | 도로명·지번 뒤 모든 숫자와 `A동` 같은 동 이름 | 영등포로3길 12, 101동 → 영등포로3길 \*\*, \*\*\*동 |
| `EMAIL_ADDRESS` | 앞 2자만 | nguyen@example.com → ng\*\*\*\*@example.com |
| `CREDIT_CARD` | 앞 6자리와 뒤 4자리 | 4111-1111-1111-1111 → 4111-11\*\*-\*\*\*\*-1111 |
| `KR_VEHICLE_PLATE` | 마지막 4자리 중 앞 2자리 | 12가 3456 → 12가 \*\*56 |
| `KR_BRN` `KR_PASSPORT` `KR_DRIVER_LICENSE` `KR_HEALTH_INSURANCE` | 구분자만 남기고 모두 | 11-17-123456-21 → \*\*-\*\*-\*\*\*\*\*\*-\*\* |
| 그 밖 | `<ENTITY>`로 치환 | `<URL>` |

## 한계

믿고 쓰기 전에 알아야 할 것만 적었습니다. 엔티티별 한계는 [인식 범위와 한계](https://github.com/Bin0917/presidio-ko/blob/main/docs/recognition.md)에 있습니다.

- **이름**: 라벨이나 spaCy 단서가 없는 문맥(`과장 정재현`, `이영희씨`)과 로마자 이름(`Nguyen Van An`)은
  놓칠 수 있습니다.
- **주소**: 시도나 `주소`·`배송지` 같은 라벨이 앞에 없으면 잡지 않습니다.
- **계좌번호**: 체크섬이 없어 형식만 봅니다. 같은 모양의 주문번호·송장번호가 낮은 점수(0.1~0.4)로
  잡힙니다. `score_threshold=0.5`로 거르는 방법은
  [KR_BANK_ACCOUNT](https://github.com/Bin0917/presidio-ko/blob/main/docs/recognition.md#kr_bank_account)에
  있습니다.
- **라벨이 있어야 잡는 번호**: 건강보험증번호, 구분자 없는 계좌번호, 구분자가 없거나 섞인 12자리 면허번호입니다.
- **카드번호**: 발급사 접두로 시작하고 Luhn 검사를 통과하면 대시로 이어진 더 긴 번호의 일부도 카드로
  잡습니다.
- **업스트림이 같이 내는 엔티티**: `URL`(이메일 도메인), `DATE_TIME` 등도 나옵니다. 필요 없으면
  `analyze(entities=[...])`로 고르세요.

## 문서

- [인식 범위와 한계](https://github.com/Bin0917/presidio-ko/blob/main/docs/recognition.md): 엔티티별 형식, 점수, 오탐 가능성
- [한국식 마스킹](https://github.com/Bin0917/presidio-ko/blob/main/docs/masking.md): 겹치는 결과 처리, 규칙 바꾸기
- [분석기 구성과 직접 조립하기](https://github.com/Bin0917/presidio-ko/blob/main/docs/assembly.md): `create_korean_analyzer`가 켜는 것, `Pseudonymizer`, 엔진 직접 만들기
- [한국어 컨텍스트 강화](https://github.com/Bin0917/presidio-ko/blob/main/docs/context.md): lemma 문제와 Presidio 이슈 2212
- [업스트림과 이 패키지](https://github.com/Bin0917/presidio-ko/blob/main/docs/upstream.md): 업스트림 인식기 비교, 처리 속도

## 개발

```bash
pip install -e ".[test]"
pytest
```

`ko_core_news_sm`이 없으면 Presidio가 첫 실행 때 자동으로 내려받습니다(네트워크 필요).

## 라이선스

MIT
