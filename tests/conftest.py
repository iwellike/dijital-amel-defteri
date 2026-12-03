import os
import tempfile

_fd, _db_path = tempfile.mkstemp(suffix=".db")
os.close(_fd)
os.environ["DATABASE_URL"] = f"sqlite:///{_db_path}"
# .env'de gerçek anahtarlar olsa da testlerde dış servislere gidilmesin
for _anahtar in ("TAVILY_API_KEY", "GEMINI_API_KEY", "ANTHROPIC_API_KEY", "SMTP_KULLANICI", "SMTP_SIFRE", "SERPER_API_KEY", "GOOGLE_API_KEY"):
    os.environ[_anahtar] = ""

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

import backend.modules.tarayici as tarayici_mod  # noqa: E402
from backend.main import app  # noqa: E402
from backend.models import Kayit  # noqa: E402


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def sent_codes(monkeypatch):
    """E-posta gönderimini sahteleyip kodu teste geri verir — gerçek SMTP'ye gidilmez."""
    captured: dict[str, str] = {}

    def fake_gonder(eposta: str, kod: str) -> None:
        captured[eposta] = kod

    monkeypatch.setattr("backend.modules.kimlik._kod_gonder", fake_gonder)
    return captured


def giris_ve_dogrula(client: TestClient, sent_codes: dict, eposta: str) -> None:
    """Testlerde ortak giriş akışı: kod iste + doğrula, client'ın oturum cookie'si kalır."""
    r = client.post("/giris", json={"eposta": eposta})
    assert r.status_code == 200, r.text
    kod = sent_codes[eposta]
    r = client.post("/dogrula", json={"eposta": eposta, "kod": kod})
    assert r.status_code == 200, r.text


@pytest.fixture
def mock_dis_servisler(monkeypatch):
    """LLM ve arama kaynaklarını sahteler: gerçek Tavily/Gemini/Claude/Ollama'ya gidilmez."""
    sahte_kayit = Kayit(kaynak="web", baslik="Test Haberi", icerik="test içerik", url="https://ornek.com/1")

    for asama in ("web", "haber", "sosyal", "sizinti", "llm"):
        monkeypatch.setitem(tarayici_mod.KAYNAK_FONKSIYONLARI, asama, lambda kisi: [])
    monkeypatch.setitem(tarayici_mod.KAYNAK_FONKSIYONLARI, "web", lambda kisi: [sahte_kayit])

    # risk=veri_ifsasi: tovbe.aksiyon_sec icin kaldirma_talebi onerisi tetikler
    monkeypatch.setattr(
        "backend.modules.defter.sor_json",
        lambda prompt: {"duygu": "olumsuz", "dogruluk": "dogru", "risk": "veri_ifsasi"},
    )
    monkeypatch.setattr("backend.modules.tovbe.sor", lambda prompt: "Sahte taslak metin.")
