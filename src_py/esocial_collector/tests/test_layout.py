from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]


def test_expected_folders_exist() -> None:
    expected = [
        ROOT / "docs",
        ROOT / "sql" / "postgres",
        ROOT / "storage" / "raw" / "rubricas",
        ROOT / "storage" / "raw" / "totalizadores",
        ROOT / "storage" / "raw" / "gestao_folha",
    ]
    for folder in expected:
        assert folder.exists()
