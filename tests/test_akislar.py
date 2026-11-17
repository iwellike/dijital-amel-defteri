from tests.conftest import giris_ve_dogrula


def test_dogrulama_akisi(client, sent_codes):
    r = client.post("/giris", json={"eposta": "alice@test.com"})
    assert r.status_code == 200

    # yanlis kod reddedilir
    r = client.post("/dogrula", json={"eposta": "alice@test.com", "kod": "000000"})
    assert r.status_code == 400

    # dogru kod kabul edilir ve oturum cookie'si verir
    kod = sent_codes["alice@test.com"]
    r = client.post("/dogrula", json={"eposta": "alice@test.com", "kod": kod})
    assert r.status_code == 200
    assert "oturum" in r.cookies

    # cookie ile kimlik dogrulanabilir
    r = client.get("/ben")
    assert r.status_code == 200
    assert r.json()["eposta"] == "alice@test.com"

    # cikis sonrasi oturum gecersiz
    r = client.post("/cikis")
    assert r.status_code == 200
    r = client.get("/ben")
    assert r.status_code == 401


def test_admin_eposta_otp_atlar(client, sent_codes, monkeypatch):
    monkeypatch.setenv("ADMIN_EPOSTA", "admin@test.com")

    r = client.post("/giris", json={"eposta": "admin@test.com"})
    assert r.status_code == 200
    assert r.json()["detay"] == "dogrulandi"
    assert "oturum" in r.cookies
    assert "admin@test.com" not in sent_codes  # kod hic gonderilmedi

    r = client.get("/ben")
    assert r.status_code == 200
    assert r.json()["eposta"] == "admin@test.com"


def test_admin_olmayan_eposta_normal_otp_akisindan_gecer(client, sent_codes, monkeypatch):
    monkeypatch.setenv("ADMIN_EPOSTA", "admin@test.com")

    r = client.post("/giris", json={"eposta": "alice@test.com"})
    assert r.json()["detay"] == "kod gonderildi"
    assert "alice@test.com" in sent_codes


def test_5_yanlis_denemede_kod_iptal_olur(client, sent_codes):
    client.post("/giris", json={"eposta": "deneme@test.com"})
    gercek_kod = sent_codes["deneme@test.com"]

    for _ in range(5):
        r = client.post("/dogrula", json={"eposta": "deneme@test.com", "kod": "999999"})
        assert r.status_code == 400

    # 5 yanlistan sonra gercek kod da artik gecersiz
    r = client.post("/dogrula", json={"eposta": "deneme@test.com", "kod": gercek_kod})
    assert r.status_code == 400


def test_ayni_epostaya_hizli_ikinci_kod_istegi_reddedilir(client, sent_codes):
    r1 = client.post("/giris", json={"eposta": "hizli@test.com"})
    assert r1.status_code == 200
    r2 = client.post("/giris", json={"eposta": "hizli@test.com"})
    assert r2.status_code == 429


def test_baskasinin_epostasi_icin_tarama_baslatilamaz(client, sent_codes):
    """Giris yapan kullanici sadece KENDI dogruladigi eposta icin tarama baslatabilir -
    farkli bir eposta (baskasini sorgulamaya calismak, HIBP/Holehe'yi baskasinin epostasina
    karsi calistirmak) sunucu tarafinda reddedilmeli, sadece arayuzde engellenmemeli."""
    giris_ve_dogrula(client, sent_codes, "alice3@test.com")
    r = client.post("/tarama", json={"ad_soyad": "Birisi", "eposta": "baskasi@test.com"})
    assert r.status_code == 403


def test_baskasinin_taramasina_erisememe(client, sent_codes, mock_dis_servisler):
    giris_ve_dogrula(client, sent_codes, "alice2@test.com")
    r = client.post("/tarama", json={"ad_soyad": "Alice", "eposta": "alice2@test.com"})
    assert r.status_code == 200
    tarama_id = r.json()["tarama_id"]

    # alice kendi taramasini gorebilir, tamamlanmis ve icinde kayit/oneri var
    r = client.get(f"/tarama/{tarama_id}")
    assert r.status_code == 200
    detay = r.json()
    assert detay["durum"] == "bitti"
    assert len(detay["kayitlar"]) == 1
    assert len(detay["tovbe"]) == 1
    oneri_id = detay["tovbe"][0]["id"]

    # bob ile giris yap, alice'in taramasina erisemez
    giris_ve_dogrula(client, sent_codes, "bob2@test.com")
    r = client.get(f"/tarama/{tarama_id}")
    assert r.status_code == 403

    # bob'un gecmis listesi bos (kendi taramasi yok)
    r = client.get("/tarama")
    assert r.status_code == 200
    assert r.json() == []

    # bob alice'in tovbe onerisini de degistiremez
    r = client.patch(f"/tovbe/{oneri_id}", json={"durum": "yapildi"})
    assert r.status_code == 403


def test_kaynak_hata_verince_tarama_durmaz(client, sent_codes, mock_dis_servisler, monkeypatch):
    import backend.modules.tarayici as tarayici_mod

    def patlayan_kaynak(kisi):
        raise ConnectionError("simulasyon: kaynak erisilemez")

    monkeypatch.setitem(tarayici_mod.KAYNAK_FONKSIYONLARI, "haber", patlayan_kaynak)

    giris_ve_dogrula(client, sent_codes, "carol@test.com")
    r = client.post("/tarama", json={"ad_soyad": "Carol", "eposta": "carol@test.com"})
    assert r.status_code == 200
    tarama_id = r.json()["tarama_id"]

    r = client.get(f"/tarama/{tarama_id}")
    assert r.status_code == 200
    detay = r.json()

    # tarama hataya ragmen tamamlanmis olmali
    assert detay["durum"] == "bitti"
    # hatali kaynak kaydedilmis olmali
    assert any(h.startswith("haber:") for h in detay["hatalar"])
    # digerleri (web) calismaya devam etmis, kayit gelmis
    assert len(detay["kayitlar"]) == 1
    assert detay["kayitlar"][0]["kaynak"] == "web"
