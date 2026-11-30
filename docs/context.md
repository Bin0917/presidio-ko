# 한국어 컨텍스트 강화

[README로 돌아가기](../README.md)

Presidio 기본 컨텍스트 강화기(`LemmaContextAwareEnhancer`)는 컨텍스트 단어를 원문이 아니라 lemma와
비교합니다. 그런데 한국어 spaCy 모델(`ko_core_news_*`)의 lemma는 형태소를 `+`로 잇고 분절 위치도
불규칙합니다.

| 원문 | lemma |
|---|---|
| `연락처가` | `연+락처+가` |
| `전화번호로` | `전+화번+호로` |
| `은행계좌` | `+은+행+계+좌` |
| `주민등록번호는` | `주민등+록번+호는` |

그래서 `연락처`, `전화`, `계좌`, `주민등록번호` 같은 컨텍스트 단어가 대부분 매칭되지 않습니다.
`KoreanContextAwareEnhancer`는 lemma 자리에 토큰 원문을 넣고, 나머지는 기본 강화기를 그대로 씁니다. 앞
5단어 윈도, 부분 문자열 매칭, 점수 +0.35·최소 0.4가 그렇습니다. 생성자 인자도
`LemmaContextAwareEnhancer`와 같아서 계수와 윈도를 똑같이 조정할 수 있습니다.

엔진 단위 설정이므로 업스트림 한국형 recognizer에도 적용됩니다. spaCy 문서 언어가 `ko`일 때만 바꾸므로
다국어 엔진의 다른 언어 문서는 기본 강화기와 똑같이 동작합니다. 아래는 `ko_core_news_sm` 3.8.0으로 잰
결과입니다.

| 문장 | 엔티티 | 기본 강화기 | `KoreanContextAwareEnhancer` |
|---|---|---|---|
| `연락처가 010-1234-5678입니다` | `KR_PHONE` | 0.5 | 0.85 |
| `전화번호로 010-1234-5678` | `KR_PHONE` | 0.5 | 0.85 |
| `은행계좌 110-123-456789` | `KR_BANK_ACCOUNT` | 0.4 | 0.75 |
| `급여계좌는 110-123-456789` | `KR_BANK_ACCOUNT` | 0.4 | 0.75 |
| `외국인등록번호는 900101-5234567` | `KR_FRN` (업스트림) | 0.5 | 0.85 |

윈도는 기본 강화기처럼 문장이나 줄 경계를 가리지 않고 앞 5단어를 봅니다. 그래서 라벨과 값을 줄을 나눠
쓴 양식(`계좌번호` 다음 줄에 `110-123-456789`)도 강화됩니다. 대신 앞 문장에 나온 단어로도 점수가
오릅니다. `계좌 개설 안내입니다.` 다음 줄의 `주문번호 2024-123-456789`가 0.75가 됩니다.

## Presidio 이슈 2212

[microsoft/presidio#2212](https://github.com/microsoft/presidio/issues/2212)는 한국어 문서에서 `KR_RRN`
컨텍스트 강화가 발동하지 않는 문제입니다.

`KrRrnRecognizer.CONTEXT`에는 영어 단어만 있습니다.

```
["Korean RRN", "Korean Resident Registration Number",
 "Resident Registration Number", "RRN", "rrn", "rrn#"]
```

같은 파일의 `KrFrnRecognizer`는 `외국인등록번호`, `외국인번호`를 갖고 있는데 주민등록번호만 빠져
있습니다. 그래서 "주민등록번호: 900101-1234567" 같은 한국어 문서에서 컨텍스트로 점수가 오르지 않습니다.
이슈는 `주민등록번호`, `주민번호`, `신분증`, `본인인증` 추가를 제안하고, 이를 반영한 PR
[#2213](https://github.com/microsoft/presidio/pull/2213),
[#2258](https://github.com/microsoft/presidio/pull/2258)이 열려 있습니다(2026-11-26 기준 미병합).
lemma 분절이라는 근본 원인은 별도 이슈 [#2216](https://github.com/microsoft/presidio/issues/2216)에서
논의 중입니다.

**단어 추가만으로는 부족합니다.** 제안된 네 단어를 `CONTEXT`에 넣어도 기본 강화기는 lemma와 비교하기
때문에 다섯 문장 중 두 문장에서만 점수가 오릅니다. `KoreanContextAwareEnhancer`를 함께 쓰면 다섯 문장
모두 오릅니다.

| 문장 | 첫 어절의 lemma | 기본 강화기 | `KoreanContextAwareEnhancer` |
|---|---|---|---|
| `주민등록번호: 900101-1234567` | `주민등록번호` | 0.85 | 0.85 |
| `주민등록번호는 900101-1234567` | `주민등+록번+호는` | 0.5 | 0.85 |
| `주민번호 900101-1234567` | `주민번+호` | 0.5 | 0.85 |
| `신분증 번호 900101-1234567` | `신분+증` | 0.5 | 0.85 |
| `본인인증 900101-1234567` | `본인인증` | 0.85 | 0.85 |

`create_korean_analyzer()`는 이 네 단어를 넣은 `KrRrnRecognizer`를 등록합니다. 엔진을 직접 조립한다면
단어를 넘겨서 등록하세요. 위 표처럼 기본 강화기로는 대부분 발동하지 않으므로
`KoreanContextAwareEnhancer`를 쓰는 엔진에 등록해야 합니다.

```python
KrRrnRecognizer(context=KrRrnRecognizer.CONTEXT + ["주민등록번호", "주민번호", "신분증", "본인인증"])
```
