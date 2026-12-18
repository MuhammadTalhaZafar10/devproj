from pathlib import Path


def test_source_files_exist():
    root = Path(__file__).resolve().parents[2]
    assert (root / "backend/app.py").exists()
    assert (root / "frontend/package.json").exists()
    assert (root / "README.md").exists()
    for name in ("backend-ci.yml", "frontend-ci.yml", "integration-e2e.yml", "ml-ci.yml"):
        assert (root / ".github/workflows" / name).exists()
    assert (root / "backend-php/composer.json").exists()
    assert (root / "compose.yaml").exists()
    assert (root / ".github/workflows/pages.yml").exists()
