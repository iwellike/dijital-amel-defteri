import pytest

from backend import llm


def test_sor_json_liste_icindeki_tek_nesneyi_acar(monkeypatch):
    """Gercek bug: bazi modeller tek etiket nesnesini '[{...}]' seklinde donduruyor."""
    monkeypatch.setattr(llm, "sor", lambda prompt: '[{"duygu": "notr"}]')
    assert llm.sor_json("herhangi") == {"duygu": "notr"}


def test_sor_json_coklu_liste_hata_firlatir(monkeypatch):
    monkeypatch.setattr(llm, "sor", lambda prompt: '[{"a": 1}, {"b": 2}]')
    with pytest.raises(ValueError):
        llm.sor_json("herhangi")


def test_sor_json_normal_nesne_calisir(monkeypatch):
    monkeypatch.setattr(llm, "sor", lambda prompt: '{"duygu": "olumlu"}')
    assert llm.sor_json("herhangi") == {"duygu": "olumlu"}
