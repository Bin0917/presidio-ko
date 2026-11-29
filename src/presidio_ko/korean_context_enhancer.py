import copy
from bisect import bisect_right

from presidio_analyzer.context_aware_enhancers import LemmaContextAwareEnhancer


class _TokenStarts(list):
    def __init__(self, starts, tokens):
        super().__init__(starts)
        self.ends = [
            start + len(token) for start, token in zip(starts, tokens, strict=True)
        ]


class KoreanContextAwareEnhancer(LemmaContextAwareEnhancer):
    def enhance_using_context(
        self, text, raw_results, nlp_artifacts, recognizers, context=None
    ):
        tokens = nlp_artifacts.tokens if nlp_artifacts is not None else None
        if tokens:
            nlp_artifacts = copy.copy(nlp_artifacts)
            nlp_artifacts.tokens_indices = _TokenStarts(
                nlp_artifacts.tokens_indices, tokens
            )
            if tokens.lang_ == "ko":
                nlp_artifacts.lemmas = [token.text for token in tokens]
                nlp_artifacts.keywords = {
                    token.text.lower()
                    for token in tokens
                    if not (token.is_stop or token.is_punct)
                }
        return super().enhance_using_context(
            text, raw_results, nlp_artifacts, recognizers, context
        )

    def _find_index_of_match_token(self, word, start, tokens, tokens_indices):
        if not isinstance(tokens_indices, _TokenStarts):
            return super()._find_index_of_match_token(
                word, start, tokens, tokens_indices
            )
        index = bisect_right(tokens_indices.ends, start)
        if index == len(tokens_indices):
            return super()._find_index_of_match_token(
                word, start, tokens, tokens_indices
            )
        return index
