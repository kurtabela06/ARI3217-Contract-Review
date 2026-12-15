import pandas as pd
import pytest

from contract_review import validate_data


@pytest.mark.parametrize(
    ("end", "expected_code"),
    [(5, 0), (6, 1)],
    ids=["valid-offset", "offset-past-end"],
)
def test_validation_command(monkeypatch, capsys, end, expected_code):
    contracts = pd.DataFrame(
        {"contract_id": [1], "title": ["Synthetic"], "text": ["Hello"]}
    )
    spans = pd.DataFrame(
        {"contract_id": [1], "category": ["Example"], "start": [0], "end": [end]}
    )
    questions = pd.DataFrame(
        {"category": ["Example"], "question": ["What does it say?"]}
    )

    monkeypatch.setattr(validate_data, "load_settings", lambda: {"data_path": "unused"})
    monkeypatch.setattr(
        validate_data, "load_cuad", lambda _path: (contracts, spans, questions)
    )

    assert validate_data.main() == expected_code

    output = capsys.readouterr()
    if expected_code == 0:
        assert "Data validation passed" in output.out
    else:
        assert "invalid offsets or contract IDs" in output.err
