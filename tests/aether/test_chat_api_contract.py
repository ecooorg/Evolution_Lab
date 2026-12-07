from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
WORKER=(ROOT/"aether-api/worker.js").read_text(encoding="utf-8")
PULSE=(ROOT/".github/workflows/aether_pulse.yml").read_text(encoding="utf-8")
DEPLOY=(ROOT/".github/workflows/aether_api_deploy.yml").read_text(encoding="utf-8")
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
    assert 'conversation_context=list.slice(-10)' in WORKER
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
