from aether.skills import web_search as search_module


def test_web_search_is_disabled_by_default(monkeypatch):
    monkeypatch.delenv("ENABLE_WEB_SEARCH",raising=False)
    assert search_module.web_search("test")["status"]=="disabled"


def test_web_search_skips_ordinary_chat_turns(monkeypatch):
    monkeypatch.setenv("ENABLE_WEB_SEARCH","true")
    assert search_module.web_search("Привет, как дела?")["status"]=="skipped"


def test_web_search_uses_jina_search_endpoint(monkeypatch):
    seen={}
    class FakeResponse:
        def __enter__(self): return self
        def __exit__(self,*args): return False
        def read(self,n): return b"search results"
    def fake_urlopen(request,timeout):
        seen["url"]=request.full_url
        seen["timeout"]=timeout
        return FakeResponse()
    monkeypatch.setenv("ENABLE_WEB_SEARCH","true")
    monkeypatch.setenv("JINA_SEARCH_BASE_URL","https://s.jina.ai")
    monkeypatch.setattr(search_module,"urlopen",fake_urlopen)
    result=search_module.web_search("Найди информацию об Aether cognitive architecture")
    assert result=={"status":"completed","content":"search results"}
    assert seen["url"].startswith("https://s.jina.ai/")
    assert seen["timeout"]==12


def test_reader_rejects_non_http_and_local_urls():
    assert search_module.read_web_url("file:///etc/passwd")["status"]=="rejected"
    assert search_module.read_web_url("http://127.0.0.1/admin")["status"]=="rejected"
    assert search_module.read_web_url("http://localhost/")["status"]=="rejected"

def test_web_search_reads_top_result_with_configured_reader(monkeypatch):
    calls=[]
    class FakeResponse:
        def __init__(self,body): self.body=body
        def __enter__(self): return self
        def __exit__(self,*args): return False
        def read(self,n): return self.body.encode()
    def fake_urlopen(request,timeout):
        calls.append(request.full_url)
        if request.full_url.startswith("https://s.jina.ai/"):
            return FakeResponse("Found: https://example.com/article")
        return FakeResponse("Article details from Reader")
    monkeypatch.setenv("ENABLE_WEB_SEARCH","true")
    monkeypatch.setenv("JINA_SEARCH_BASE_URL","https://s.jina.ai")
    monkeypatch.setenv("JINA_READER_BASE_URL","https://r.jina.ai")
    monkeypatch.setattr(search_module,"urlopen",fake_urlopen)
    result=search_module.web_search("Найди свежую информацию")
    assert result["status"]=="completed"
    assert "Article details from Reader" in result["content"]
    assert calls==["https://s.jina.ai/"+search_module.quote("Найди свежую информацию",safe=""),
                   "https://r.jina.ai/https://example.com/article"]
