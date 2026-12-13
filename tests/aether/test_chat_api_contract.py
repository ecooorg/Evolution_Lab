from repo_role import production_workflow_only
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
WORKER=(ROOT/"aether-api/worker.js").read_text(encoding="utf-8")
PULSE=(ROOT/".github/workflows/aether_pulse.yml").read_text(encoding="utf-8")
DEPLOY=(ROOT/".github/workflows/aether_api_deploy.yml").read_text(encoding="utf-8")
PAGES=(ROOT/".github/workflows/aether_pages.yml").read_text(encoding="utf-8")
APP=(ROOT/"aether-ui/app.js").read_text(encoding="utf-8")


def test_worker_enforces_owner_only_oauth_and_secure_session():
    assert 'toLowerCase()!==OWNER' in WORKER
    assert 'HttpOnly; Secure; SameSite=Lax' in WORKER
    assert 'SESSION_ENCRYPTION_KEY' in WORKER
    assert 'await seal(item,env.SESSION_ENCRYPTION_KEY)' in WORKER
    assert 'unseal(value,env.SESSION_ENCRYPTION_KEY)' in WORKER
    assert 'target.searchParams.set("code_challenge_method","S256")' in WORKER
    assert 'repository_id:1405636802' in WORKER


def test_private_messages_are_encrypted_before_workflow_dispatch():
    assert 'encrypted_payload:await seal({message:text,conversation_context}' in WORKER
    assert 'private_message=args.owner_message' in (ROOT/'aether/main.py').read_text(encoding='utf-8')
    assert '--conversation-context-file' in (ROOT/'aether/main.py').read_text(encoding='utf-8')
    assert 'conversation_context=fitContext(text,list)' in WORKER and 'items.slice(-10)' in WORKER
    assert 'persist=not private_message' in (ROOT/'aether/core/loop.py').read_text(encoding='utf-8')
    assert 'encrypted_payload:' in PULSE
    assert 'createDecipheriv("aes-256-gcm"' in PULSE
    assert 'AETHER_SESSION_ENCRYPTION_KEY' in PULSE


def test_workflow_returns_only_correlated_response_to_worker():
    assert 'MESSAGE_ID' in PULSE
    assert '/api/result' in PULSE
    assert 'AETHER_API_WEBHOOK_SECRET' in PULSE
    assert 'AETHER_WORKFLOW_SECRET' in WORKER
    assert 'target.status=body.status==="failed"?"failed":"completed"' in WORKER
    assert 'Return private chat failure to owner' in PULSE
    assert '["queued","failed"].includes(message.status)' in APP


def test_worker_deploy_serves_pwa_on_same_origin():
    assert 'directory = "./aether-ui"' in DEPLOY
    assert 'binding = "ASSETS"' in DEPLOY
    assert 'window.AETHER_API_URL = location.origin' in WORKER
    assert 'location.replace(CHAT_URL)' in APP


def test_browser_never_contains_github_or_gemini_credentials():
    assert "GEMINI_API_KEY" not in APP
    assert "GITHUB_APP_CLIENT_SECRET" not in APP
    assert "GITHUB_APP_CLIENT_ID" not in APP
    assert "SESSION_ENCRYPTION_KEY" not in APP


def test_restricted_app_secret_names_and_api_url_fallback():
    assert 'GITHUB_APP_CLIENT_ID: ${{ secrets.APP_CLIENT_ID }}' in DEPLOY
    assert 'GITHUB_APP_CLIENT_SECRET: ${{ secrets.APP_CLIENT_SECRET }}' in DEPLOY
    assert 'vars.AETHER_API_URL || vars.AETHER_CHAT_URL' in PULSE


def test_worker_serves_public_pwa_assets_before_session_authentication():
    config_route=WORKER.index('if(url.pathname==="/config.js"')
    asset_route=WORKER.index('if(env.ASSETS&&["GET","HEAD"].includes(request.method)')
    auth_gate=WORKER.index('if(!current||current.login.toLowerCase()!==OWNER)')
    assert config_route < auth_gate
    assert asset_route < auth_gate
    assert 'window.AETHER_API_URL = location.origin;' in WORKER


def test_chat_never_falls_back_to_public_github_issues():
    assert 'issues?state=open' not in APP
    assert 'channel.html_url' not in APP
    assert 'github-send-link' not in APP
    assert 'Create channel' not in (ROOT/'aether-ui/index.html').read_text(encoding='utf-8')
    assert 'Public sending through GitHub Issues is disabled' in APP


def test_worker_webhook_fails_closed_and_is_idempotent():
    assert '!env.AETHER_WORKFLOW_SECRET||!constantTimeEqual' in WORKER
    assert 'constantTimeEqual' in WORKER
    assert 'message_not_pending' in WORKER
    assert 'duplicate:true' in WORKER
    assert 'boundedJson(request,20000)' in WORKER


def test_cookie_mutations_require_an_explicit_same_origin_header():
    assert 'return !origin||origin===allowed' in WORKER
    assert 'function sameOriginMutation(request,env)' in WORKER
    assert 'request.method==="POST"&&!sameOriginMutation(request,env)' in WORKER


def test_runtime_config_is_valid_javascript_and_worker_webhook_requires_configured_secret():
    assert r'window.AETHER_API_URL = location.origin;\n' in WORKER
    assert '!env.AETHER_WORKFLOW_SECRET||!constantTimeEqual' in WORKER


@production_workflow_only
def test_pages_console_redirects_to_the_private_worker_by_default():
    assert 'process.env.AETHER_CHAT_URL || "https://aether-chat-api.ecooorg.workers.dev"' in PAGES
    assert 'location.replace(CHAT_URL)' in APP


@production_workflow_only
def test_worker_deployment_smoke_checks_public_assets_and_protected_api():
    assert 'html=$(curl --fail --silent --show-error "$url/")' in DEPLOY
    assert 'config=$(curl --fail --silent --show-error "$url/config.js")' in DEPLOY
    assert 'test "$api_status" = "401"' in DEPLOY
    assert "grep -F 'authentication_required'" in DEPLOY


@production_workflow_only
def test_private_chat_workflow_uses_the_deployed_worker_when_no_url_variable_is_set():
    assert "vars.AETHER_API_URL || vars.AETHER_CHAT_URL || 'https://aether-chat-api.ecooorg.workers.dev'" in PULSE


def test_deploy_worker_url_parser_uses_a_single_regex_escape():
    assert "workers\\\\.dev" not in DEPLOY
    assert "workers\\.dev" in DEPLOY


@production_workflow_only
def test_worker_smoke_probes_private_messages_endpoint_not_public_session_status():
    assert '"$url/api/messages"' in DEPLOY
    assert 'test "$api_status" = "401"' in DEPLOY


def test_private_chat_package_queue_entry_uses_real_markdown_newlines():
    queue=(ROOT/"NEXT.md").read_text(encoding="utf-8")
    assert r"\n\n### GROUND verification iterations" not in queue
    assert "P1.7 — Private Aether chat transport" in queue


def test_chat_updates_incrementally_without_rebuilding_or_forcing_scroll_on_every_poll():
    assert "host.replaceChildren()" not in APP.split("async function loadRuns()")[0]
    assert "messageSignatures" in APP
    assert "syncMessages(data.messages||[],options)" in APP
    assert 'setInterval(' not in APP
    assert 'schedulePoll(10000)' in APP
    assert 'new-messages' in (ROOT/'aether-ui/index.html').read_text(encoding='utf-8')
    assert 'aether-chat-v15' in (ROOT/'aether-ui/sw.js').read_text(encoding='utf-8')
    assert 'const host=$("messages"),wasAtBottom=nearBottom(host),oldTop=host.scrollTop;' in APP
    assert 'if(previous===signature)continue;' in APP
    assert 'else if(!wasAtBottom&&changed){if(added)showNewMessages(newMessageCount+added);host.scrollTop=oldTop}' in APP
    assert 'if(polling||!authenticated||document.hidden)return;' in APP
    assert 'schedulePoll(document.hidden?15000:10000);' in APP
    assert 'document.addEventListener("visibilitychange"' in APP


def test_package_one_records_deployment_and_owner_confirmed_acceptance_gates():
    queue=(ROOT/"NEXT.md").read_text(encoding="utf-8")
    assert "dedicated owner-only signing workflow" in queue
    assert "48511531099" in queue
    assert "Owner has now confirmed installed-PWA OAuth, private send/reply" in queue
    assert "Owner manually verified the installed PWA" in queue
    assert "explicit result received: PASS" in queue
    assert "G5 shadow" in queue
    assert "48518198484" in queue
    assert "ubuntu-24.04" in queue
    assert "same-code no-change acceptance `48518198484` passed on `ubuntu-24.04`" in queue
    assert "full matrix" in queue
    assert "workflow_dispatch acceptance" in queue
    assert "the full matrix and workflow_dispatch acceptance on exact SHA" in queue


def test_conversation_context_is_fitted_to_the_github_dispatch_limit():
    """BUG-01: ten 12000-character replies alone exceed 65535 characters once sealed; the context is cut by real size."""
    import json
    import subprocess
    source = WORKER[WORKER.index("const MAX_SEALED_CHARS"):WORKER.index("async function unseal")]
    assert "conversation_context=fitContext(text,list)" in WORKER
    script = source + """
const reply = "я".repeat(12000);
const items = Array.from({length: 10}, (_, i) => ({role: i % 2 ? "assistant" : "user", content: reply}));
const sealed = (text, ctx) => Math.ceil((new TextEncoder().encode(JSON.stringify({message: text, conversation_context: ctx})).length + 28) * 4 / 3);
const text = "x".repeat(6000);
const full = fitContext(text, items), huge = fitContext(text, [{role: "assistant", content: "я".repeat(60000)}]);
const small = fitContext("hi", [{role: "user", content: "a"}, {role: "assistant", content: "b"}]);
console.log(JSON.stringify({n: full.length, size: sealed(text, full), newest: full.at(-1).content === reply,
  hugeSize: sealed(text, huge), hugeKept: huge.length, small: small.length}));
"""
    out = subprocess.run(["node", "--input-type=module", "-e", script], capture_output=True, text=True, check=True).stdout
    result = json.loads(out)
    assert 1 <= result["n"] < 10 and result["size"] <= 60000 < 65535 and result["newest"]
    assert result["hugeKept"] == 1 and result["hugeSize"] <= 60000 and result["small"] == 2
