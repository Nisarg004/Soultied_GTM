import zipfile

from fastapi.testclient import TestClient

from gtm.api import create_app
from scripts.export_zip import build
from tests.conftest import ev


def test_profiles_can_be_added_but_never_for_erased_users(conn):
    client = TestClient(create_app(conn))
    body = {"name": "Aanya", "email": "a@test.dev", "colourway": 2}
    assert client.put("/profiles/usr_a", json=body).status_code == 200
    assert conn.execute("SELECT name FROM profiles").fetchone()["name"] == "Aanya"
    client.post("/events", json=ev("place_created"))
    client.delete("/users/usr_a")
    assert client.put("/profiles/usr_a", json=body).status_code == 410
    assert conn.execute("SELECT COUNT(*) FROM profiles").fetchone()[0] == 0


def test_export_leaves_out_secrets_databases_and_outputs(tmp_path):
    root = tmp_path / "repo"
    keep = ["README.md", ".env.example", "gtm/api.py", "assets/PixelifySans.ttf", ".streamlit/config.toml"]
    drop = [".env", ".env.local", "data/gtm.db", "x.db-wal", "out/impact.csv", ".venv/bin/python", ".git/config",
            "gtm/__pycache__/a.pyc", "old.zip", ".streamlit/secrets.toml", ".DS_Store"]
    for name in keep + drop:
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text("x")
    target = build(root, tmp_path / "out.zip")
    with zipfile.ZipFile(target) as archive:
        assert {n.split("/", 1)[1] for n in archive.namelist()} == set(keep)
