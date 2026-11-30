# 업스트림과 이 패키지

[README로 돌아가기](../README.md)

presidio-analyzer 2.2.366 기준입니다. 2.2.365 이상에서 동작합니다.

## 업스트림에 이미 있는 것과 이 패키지가 채우는 것

Presidio 한국형 인식기 다섯 개는 기본 설정(`default_recognizers.yaml`)에서 `enabled: false`입니다. 그래서
`AnalyzerEngine`에 한국어 엔진만 넘기면 주민등록번호도 잡지 않습니다. `create_korean_analyzer`는 이
인식기들을 `ko`로 켭니다.

| 구분 | 제공 | 검증 | 비고 |
|---|---|---|---|
| `KR_RRN` 주민등록번호 | Presidio `KrRrnRecognizer` | 체크섬(mod 11), 지역코드 | 컨텍스트가 영어뿐. [이슈 2212](context.md#presidio-이슈-2212) |
| `KR_FRN` 외국인등록번호 | Presidio `KrFrnRecognizer` | 체크섬 | |
| `KR_BRN` 사업자등록번호 | Presidio `KrBrnRecognizer` | 체크섬 | |
| `KR_PASSPORT` 여권번호 | Presidio `KrPassportRecognizer` | 형식 | 2.2.364는 기본 `supported_language`가 `"kr"`이라 `language="ko"` 분석에서 빠짐. 2.2.365에서 수정([#2170](https://github.com/microsoft/presidio/pull/2170)). `create_korean_analyzer`는 `"ko"`로 등록 |
| `KR_DRIVER_LICENSE` 운전면허번호 | Presidio `KrDriverLicenseRecognizer` | 지역코드 | |
| `PHONE_NUMBER` 전화번호(범용) | Presidio `PhoneRecognizer` | libphonenumber | 기본 지역에 한국이 없음. `KR_PHONE`과 같은 번호를 이중 보고해서 `create_korean_analyzer`는 뺍니다 |
| `CREDIT_CARD` 카드번호 | Presidio `CreditCardRecognizer` | Luhn | 기본 설정은 `en`·`es`·`it`·`pl`에만 등록. `create_korean_analyzer`는 패턴을 보강해 `ko`로 등록 |
| **`KR_PHONE`** 휴대폰·유선전화 | **이 패키지** `KrPhoneRecognizer` | 형식 | 한국 번호 전용 엔티티, 한국어 컨텍스트 |
| **`KR_BANK_ACCOUNT`** 계좌번호 | **이 패키지** `KrBankAccountRecognizer` | 형식(체크섬 불가) | 업스트림 릴리스에는 없음. [#2215](https://github.com/microsoft/presidio/pull/2215) PR 진행 중 |
| 컨텍스트 강화 | Presidio `LemmaContextAwareEnhancer` | | 컨텍스트 단어를 lemma와 비교해서 한국어에서는 대부분 실패 |
| **한국어 컨텍스트 강화** | **이 패키지** `KoreanContextAwareEnhancer` | | 토큰 원문과 비교. 업스트림 한국형 recognizer에도 적용 |

## 결과가 많은 문서의 처리 속도

Presidio 2.2.364는 결과마다 다른 모든 결과와 비교해 중복을 지웠고, 컨텍스트 강화기는 지금도 결과마다
토큰을 처음부터 훑습니다. 둘 다 결과 수의 제곱에 비례해 느려집니다.

- 중복 제거는 Presidio 2.2.365에서 고쳐졌습니다. 그래서 0.2.3부터 2.2.365 이상을 요구합니다.
- `KoreanContextAwareEnhancer`는 토큰 위치를 이진 탐색으로 찾습니다.

전화번호가 많은 5만 자 문서에서 spaCy 처리를 뺀 분석 시간이 0.2.1에서 7초, 0.2.3에서 1초입니다(둘 다
Presidio 2.2.365).
