# 분석기 구성과 직접 조립하기

[README로 돌아가기](../README.md)

## create_korean_analyzer가 하는 일

`create_korean_analyzer(model_name="ko_core_news_sm", nlp_engine=None)`은 다음을 모두 켠
`AnalyzerEngine`을 돌려줍니다.

- 한국어 spaCy 엔진. spaCy 인물 라벨 `PS`를 `PERSON`으로 연결합니다.
- 이 패키지의 인식기와, 기본 설정에서 꺼져 있는 Presidio 한국형 인식기(`KR_RRN`, `KR_FRN`, `KR_BRN`,
  `KR_PASSPORT`, `KR_DRIVER_LICENSE`). 카드·이메일 인식기는 한글 옆에서도 잡도록 패턴을 보강해 `ko`로
  등록합니다.
- `KoreanContextAwareEnhancer`. [한국어 컨텍스트 강화](context.md)를 보세요.

업스트림 `PhoneRecognizer`와 `SpacyRecognizer`는 같은 번호·사람을 `PHONE_NUMBER`와 `PERSON`으로 한 번 더
보고하므로 뺍니다.

## Pseudonymizer

`Pseudonymizer`는 한 대화에 하나를 씁니다. 같은 원문은 같은 자리표시자를 받고 번호는 호출을 넘어
이어집니다. `restore`는 자신이 발급한 자리표시자만 바꾸고 LLM이 만든 다른 `[..]`는 그대로 둡니다.
자리표시자의 한국어 이름은 `presidio_ko.ENTITY_LABELS`에 있습니다.

## 직접 조립하기

`create_korean_analyzer`를 쓰지 않고 엔진을 직접 만들 수도 있습니다. 기본 `AnalyzerEngine()`은 영어
모델만 올리므로 `language="ko"`로 분석하면 `KeyError: 'ko'`로 실패합니다. 한국어 NLP 엔진을 넘기고,
`presidio_ko.KOREAN_RECOGNIZERS`를 등록하세요.

```python
from presidio_analyzer import AnalyzerEngine
from presidio_analyzer.nlp_engine import NlpEngineProvider

from presidio_ko import KOREAN_RECOGNIZERS, KoreanContextAwareEnhancer

nlp_engine = NlpEngineProvider(nlp_configuration={
    "nlp_engine_name": "spacy",
    "models": [{"lang_code": "ko", "model_name": "ko_core_news_sm"}],
}).create_engine()
analyzer = AnalyzerEngine(
    nlp_engine=nlp_engine,
    supported_languages=["ko"],
    context_aware_enhancer=KoreanContextAwareEnhancer(),
)
for recognizer in KOREAN_RECOGNIZERS:
    analyzer.registry.add_recognizer(recognizer)
```

`context_aware_enhancer`를 빼면 `연락처는` 같은 컨텍스트 단어가 매칭되지 않아 점수가 올라가지 않습니다.
경고 없이 조용히 약해지므로 꼭 넣으세요.

이렇게 조립한 엔진에는 `create_korean_analyzer`가 더하는 것이 빠집니다. Presidio 한국형 인식기, 보강한
카드·이메일 패턴, 전각 문자 처리, `PS` 라벨 연결이 그렇습니다. 필요하면 직접 등록하세요.
