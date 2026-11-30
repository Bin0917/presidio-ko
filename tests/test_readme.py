import re
from pathlib import Path

from presidio_analyzer import AnalyzerEngine
from presidio_anonymizer import AnonymizerEngine

from presidio_ko import Pseudonymizer, korean_mask

README = Path(__file__).parent.parent / "README.md"


def test_readme_example_prints_documented_output(capsys):
    readme = README.read_text(encoding="utf-8")
    code = re.search(r"```python\n(.*?)```", readme, re.S).group(1)
    documented = re.search(r"출력:\n\n```\n(.*?)```", readme, re.S).group(1)

    exec(code, {})

    assert capsys.readouterr().out == documented


def test_readme_comparison_shows_actual_output(nlp_engine, korean_analyzer):
    readme = README.read_text(encoding="utf-8")
    section = readme.split("## Presidio 기본 설정과 비교")[1].split("\n## ")[0]
    text, presidio, masked, pseudonymized = [
        block.removesuffix("\n")
        for block in re.findall(r"```text\n(.*?)```", section, re.S)
    ]

    presidio_analyzer = AnalyzerEngine(
        nlp_engine=nlp_engine, supported_languages=["ko"]
    )
    presidio_results = presidio_analyzer.analyze(text=text, language="ko")
    korean_results = korean_analyzer.analyze(text=text, language="ko")

    assert AnonymizerEngine().anonymize(text, presidio_results).text == presidio
    assert korean_mask(text, korean_results) == masked
    assert Pseudonymizer().pseudonymize(text, korean_results) == pseudonymized


def test_text_files_have_no_control_characters():
    root = README.parent
    paths = [
        README,
        root / "AGENTS.md",
        *root.glob("docs/*.md"),
        *root.glob("src/**/*.py"),
        *root.glob("tests/**/*.py"),
    ]
    found = [
        (path.name, line)
        for path in paths
        for line, text in enumerate(path.read_text(encoding="utf-8").splitlines(), 1)
        if re.search(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", text)
    ]
    assert found == []
