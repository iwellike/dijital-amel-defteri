from backend.llm import _claude


class _SahteBlok:
    def __init__(self, type_, text=None):
        self.type = type_
        self.text = text


class _SahteYanit:
    def __init__(self, content):
        self.content = content


class _SahteMessages:
    def create(self, **kwargs):
        # Gercek Claude davranisi: thinking acikken once bir "thinking" blogu,
        # asil cevap sonraki "text" blogunda geliyor.
        return _SahteYanit([_SahteBlok("thinking"), _SahteBlok("text", "gercek cevap")])


class _SahteAnthropic:
    def __init__(self, *a, **k):
        self.messages = _SahteMessages()


def test_claude_thinking_blogunu_atlayip_metni_bulur(monkeypatch):
    """Gercek bug: content[0] her zaman metin degil - thinking acikken ilk blok
    ThinkingBlock oluyor ve .text'i yok, AttributeError firlatiyordu."""
    monkeypatch.setattr("anthropic.Anthropic", _SahteAnthropic)
    assert _claude("soru", "claude-haiku-4-5") == "gercek cevap"
