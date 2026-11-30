# 한국식 마스킹

[README로 돌아가기](../README.md)

`korean_mask(text, results)`는 분석 결과를 README의 규칙 표대로 가린 문자열을 돌려줍니다.
개인정보보호위원회 권고와 ISMS-P 관행대로 구분자(대시·공백·점)는 두고 글자·숫자만 `*`로 바꿉니다.

## 겹치는 결과

- 같은 종류가 겹치면 하나로 합칩니다.
- 한 결과가 다른 종류를 품으면 바깥 결과를 남기고, 안쪽 결과의 규칙이 가리는 글자도 가립니다.
- 일부만 겹치면 점수가 높은 쪽을 남기고, 진 쪽의 나머지 조각도 진 쪽 규칙으로 가립니다.

탐지된 글자는 규칙이 표시하는 부분 말고는 드러나지 않습니다. 겹치는 결과에 `replace`처럼 길이가 바뀌는
operator를 쓰면 자리표시자가 잘리거나(`<PERSON>AIL_ADDRESS>`) 다른 결과의 `*`와 섞일 수 있습니다. 이때도
가린 글자는 드러나지 않습니다.

## AnonymizerEngine에 규칙을 직접 넘기지 않기

`AnonymizerEngine.anonymize`에 규칙을 직접 넘기지 말고 `korean_mask`를 쓰세요. 엔진은 기본값으로 공백을
사이에 둔 같은 종류를 하나로 합칩니다. 그래서 `010-1234-5678 010-2345-6789`의 뒤 4자리만 가리고 앞
번호를 그대로 둡니다. 겹치는 결과도 정리하지 않습니다.

## 주소

인식기가 주소의 상세 시작점을 알려주지 않으므로, 마스킹이 도로명·지번 뒤 첫 번호를 다시 찾아 숫자만
가립니다. `동`·`호` 같은 단위 글자는 남습니다.

## 규칙 바꾸기

딕셔너리를 덮어씁니다.

```python
from presidio_anonymizer.entities import OperatorConfig

from presidio_ko.masking import korean_operators

operators = korean_operators() | {"KR_PHONE": OperatorConfig("replace")}
masked = korean_mask(text, results, operators)
```
