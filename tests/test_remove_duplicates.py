import random
import time

import pytest
from presidio_analyzer import EntityRecognizer, RecognizerResult

from presidio_ko._common import UPSTREAM_REMOVE_DUPLICATES


def random_results(rng, count):
    results = []
    for _ in range(count):
        start = rng.randrange(-20, 40)
        results.append(
            RecognizerResult(
                rng.choice(["A", "B", "C"]),
                start,
                start + rng.randrange(-3, 12),
                rng.choice([0, 0.1, 0.4, 0.5, 0.85, 1.0]),
            )
        )
    results += rng.sample(results, k=count // 4)
    return results


@pytest.mark.parametrize("seed", range(300))
def test_matches_the_upstream_result(seed):
    results = random_results(random.Random(seed), 60)
    assert EntityRecognizer.remove_duplicates(results) == UPSTREAM_REMOVE_DUPLICATES(
        results
    )


def test_many_results_are_deduplicated_quickly():
    results = [
        RecognizerResult("KR_PHONE", i * 14, i * 14 + 13, 0.5) for i in range(20000)
    ]
    start = time.perf_counter()
    assert len(EntityRecognizer.remove_duplicates(results)) == 20000
    assert time.perf_counter() - start < 1
