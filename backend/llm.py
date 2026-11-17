"""Tek giriş noktası: sor(). Sağlayıcı .env'deki LLM_SAGLAYICI ile seçilir.

ollama  -> yerel, ücretsiz, veri bilgisayardan çıkmaz
gemini  -> ücretsiz katman var (Flash / Flash-Lite); ücretsiz katmanda veriler
           Google tarafından ürün geliştirmede kullanılır -> gerçek kişi verisi gönderme
claude  -> ücretli
"""
import json
import os

import httpx

VARSAYILAN_MODEL = {
    "ollama": "qwen2.5:7b",
    "gemini": "gemini-3.5-flash-lite",
    # Haiku: kisa siniflandirma/etiketleme (eslesme karari) icin yeterli, en ucuz model
    "claude": "claude-haiku-4-5",
}


def _ollama(prompt: str, model: str) -> str:
    url = os.getenv("OLLAMA_URL", "http://localhost:11434") + "/api/chat"
    r = httpx.post(url, timeout=300, json={
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "stream": False,
    })
    r.raise_for_status()
    return r.json()["message"]["content"]


def _gemini(prompt: str, model: str) -> str:
    from google import genai
    # api_key acikca verilmezse SDK GOOGLE_API_KEY ve GEMINI_API_KEY'den otomatik secim yapiyor
    # ve ikisi de varsa (burada GOOGLE_API_KEY, Custom Search icin ayri bir anahtar) yanlislikla
    # GOOGLE_API_KEY'i seciyor -> Gemini'de yetkisi olmadigindan 403 Permission denied.
    # client referansı tutulmazsa generate_content bitmeden GC'ye gidip
    # bağlantıyı kapatıyor ("client has been closed" hatası)
    client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
    return client.models.generate_content(model=model, contents=prompt).text


def _claude(prompt: str, model: str) -> str:
    from anthropic import Anthropic  # ANTHROPIC_API_KEY .env'den okunur
    cevap = Anthropic().messages.create(
        model=model, max_tokens=1024,
        messages=[{"role": "user", "content": prompt}],
    )
    # content[0] her zaman metin degil: bazi modeller varsayilan olarak once bir
    # "thinking" blogu donduruyor, asil cevap sonraki bir metin blogunda oluyor.
    return next(b.text for b in cevap.content if b.type == "text")


SAGLAYICILAR = {"ollama": _ollama, "gemini": _gemini, "claude": _claude}


def sor(prompt: str, saglayici: str | None = None) -> str:
    """saglayici verilmezse .env'deki LLM_SAGLAYICI kullanılır."""
    if saglayici is None:
        saglayici = os.getenv("LLM_SAGLAYICI", "ollama")
        model = os.getenv("LLM_MODEL") or VARSAYILAN_MODEL[saglayici]
    else:
        model = VARSAYILAN_MODEL[saglayici]
    return SAGLAYICILAR[saglayici](prompt, model)


def sor_json(prompt: str) -> dict:
    metin = sor(prompt + "\n\nSadece geçerli JSON döndür, başka bir şey yazma.")
    metin = metin.strip().removeprefix("```json").removeprefix("```").removesuffix("```")
    veri = json.loads(metin)
    if isinstance(veri, list) and len(veri) == 1:
        veri = veri[0]  # bazi modeller tek nesneyi de liste icinde donduruyor
    if not isinstance(veri, dict):
        raise ValueError(f"LLM nesne yerine {type(veri).__name__} dondurdu")
    return veri
