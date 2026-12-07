"""Optional public-web retrieval through Jina Search/Reader."""
import os
import re
import ipaddress
from urllib.parse import quote, urlsplit
from urllib.request import Request, urlopen


def web_search(query, max_chars=6000):
    enabled=os.getenv("ENABLE_WEB_SEARCH","false").strip().casefold() in {"1","true","yes","on"}
    if not enabled or not query.strip():
        return {"status":"disabled" if not enabled else "skipped","content":""}
    # Do not transmit ordinary private chat turns to a third-party search service.
    if not re.search(r"\b(search|find|research|look up|latest|news|compare|sources?)\b|найди|поищи|поиск|исследуй|сравни|актуальн|последн|новост",query,re.I):
        return {"status":"skipped","content":""}
    base=os.getenv("JINA_SEARCH_BASE_URL","https://s.jina.ai").strip().rstrip("/")
    request=Request(base+"/"+quote(query[:500],safe=""),headers={"Accept":"text/plain","User-Agent":"Aether-Research/1.0"},method="GET")
    try:
        with urlopen(request,timeout=12) as response:
            body=response.read(max_chars+1).decode("utf-8","replace")
        urls=[]
        for candidate in re.findall(r"https?://[^\s<>)]+",body):
            candidate=candidate.rstrip(".,;]")
            host=urlsplit(candidate).hostname
            if candidate not in urls and host not in {"s.jina.ai","r.jina.ai"}:
                urls.append(candidate)
        extracts=[]
        for target in urls[:2]:
            page=read_web_url(target,max_chars=1800)
            if page.get("status")=="completed":
                extracts.append("Source: "+target+"\n"+page["content"])
        combined=body[:max_chars]
        if extracts:
            combined+="\n\nReader extracts (untrusted):\n"+"\n\n".join(extracts)
        return {"status":"completed","content":combined[:max_chars]}
    except Exception as exc:
        return {"status":"unavailable","content":"","error":type(exc).__name__}


def read_web_url(url, max_chars=6000):
    parsed=urlsplit(url)
    if parsed.scheme not in {"https","http"} or not parsed.hostname:
        return {"status":"rejected","content":""}
    host=parsed.hostname.casefold()
    if host=="localhost" or host.endswith(".localhost") or host.endswith(".local"):
        return {"status":"rejected","content":""}
    try:
        address=ipaddress.ip_address(host)
        if not address.is_global:
            return {"status":"rejected","content":""}
    except ValueError:
        pass
    base=os.getenv("JINA_READER_BASE_URL","https://r.jina.ai").strip().rstrip("/")
    request=Request(base+"/"+url,headers={"Accept":"text/plain","User-Agent":"Aether-Research/1.0"})
    try:
        with urlopen(request,timeout=12) as response:
            body=response.read(max_chars+1).decode("utf-8","replace")
        return {"status":"completed","content":body[:max_chars]}
    except Exception as exc:
        return {"status":"unavailable","content":"","error":type(exc).__name__}
