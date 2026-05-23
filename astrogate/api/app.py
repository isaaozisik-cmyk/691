"""Modular FastAPI application entrypoint for AstroGate v6.9.2.

This module keeps the original v6.8 portal/scanner routes and registers the
v6.9 modular quant endpoints on the same APP object.  The Colab distribution
uses Google Colab's built-in proxyPort URL only; external tunnel services
are intentionally not used.
"""
from __future__ import annotations

import os
import json
from typing import Any, Dict, Optional

from fastapi import Query, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse

from astrogate.bootstrap import ensure_runtime_environment

ensure_runtime_environment()

from . import portal_v68 as _v68  # noqa: E402
from astrogate.services.quant_v69_service import (  # noqa: E402
    run_v69_demo,
    run_v69_from_legacy_state,
    v69_health,
)

# Re-export public v6.8 portal functions/objects for backwards compatibility.
for _name in dir(_v68):
    if not _name.startswith("_"):
        globals().setdefault(_name, getattr(_v68, _name))

APP = _v68.APP
app = APP


def _current_token() -> str:
    return str(getattr(_v68.gate, "COLAB_API_TOKEN", "") or os.environ.get("COLAB_API_TOKEN", "")).strip()


def _authorized(request: Request) -> bool:
    token = _current_token()
    return (not token) or bool(_v68._portal_authorized(request))


def _json_denied() -> JSONResponse:
    return JSONResponse(
        {
            "ok": False,
            "error": "token_required",
            "message": "Tokenli Colab proxy URL kullanın: /portal?token=... veya /v69?token=...",
            "access_mode": "colab_proxy",
        },
        status_code=401,
    )


def _token_qs(token: str) -> str:
    return ("?token=" + token) if token else ""


@APP.get("/", include_in_schema=False)
def root_redirect(request: Request):
    token = _current_token()
    return RedirectResponse(url="/portal" + _token_qs(token), status_code=302)


@APP.get("/api/v69/health")
def api_v69_health(request: Request) -> JSONResponse:
    if not _authorized(request):
        return _json_denied()
    payload = v69_health()
    payload.setdefault("access_mode", "colab_proxy")
    payload.setdefault("external_tunnel", False)
    return JSONResponse(payload)


@APP.get("/api/v69/demo")
def api_v69_demo(request: Request, symbol_count: int = Query(default=3, ge=1, le=5)) -> JSONResponse:
    if not _authorized(request):
        return _json_denied()
    return JSONResponse(run_v69_demo(symbol_count=symbol_count))


@APP.get("/api/v69/state-fusion")
def api_v69_state_fusion(request: Request, limit: int = Query(default=8, ge=1, le=30)) -> JSONResponse:
    if not _authorized(request):
        return _json_denied()
    return JSONResponse(run_v69_from_legacy_state(limit=limit))


@APP.get("/api/colab/session")
def api_colab_session(request: Request) -> JSONResponse:
    """Small runtime endpoint used by the Colab notebook to verify token wiring."""
    token = _current_token()
    if token and not _authorized(request):
        return _json_denied()
    return JSONResponse(
        {
            "ok": True,
            "access_mode": "colab_proxy",
            "external_tunnel": False,
            "token_required": bool(token),
            "token_supplied": bool(_v68._extract_colab_token(request)),
            "routes": {
                "portal": "/portal" + _token_qs(token),
                "v69": "/v69" + _token_qs(token),
                "health": "/api/portal/health",
                "v69_health": "/api/v69/health",
            },
        }
    )


@APP.get("/v69", response_class=HTMLResponse)
def v69_dashboard(request: Request) -> HTMLResponse:
    token = _current_token()
    if token and not _authorized(request):
        return HTMLResponse(_v68._token_required_html(token), status_code=401)
    token_json = json.dumps(token)
    token_suffix = _token_qs(token)
    html = f"""
<!doctype html>
<html lang="tr">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width,initial-scale=1" />
  <title>AstroGate v6.9.2 Modular Quant</title>
  <style>
    :root{{font-family:Inter,system-ui,-apple-system,Segoe UI,sans-serif;background:#0f172a;color:#e5e7eb}}
    body{{margin:0;padding:28px}}.card{{max-width:1100px;margin:0 auto;background:#111827;border:1px solid #334155;border-radius:18px;padding:24px;box-shadow:0 20px 60px rgba(0,0,0,.35)}}
    h1{{margin:0 0 8px;font-size:28px}}.muted{{color:#94a3b8}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:14px;margin:18px 0}}
    button,a.btn{{background:#2563eb;color:white;border:0;border-radius:12px;padding:11px 14px;text-decoration:none;cursor:pointer;font-weight:700}}button:hover,a.btn:hover{{background:#1d4ed8}}
    pre{{background:#020617;border:1px solid #1e293b;border-radius:14px;padding:16px;overflow:auto;max-height:620px}}.pill{{display:inline-block;border:1px solid #334155;border-radius:999px;padding:6px 10px;margin:4px;color:#cbd5e1}}
  </style>
</head>
<body>
  <div class="card">
    <h1>AstroGate v6.9.2 Modular Quant</h1>
    <p class="muted">GitHub repo kodu + Colab proxy erişimi. Harici web tünelleme kullanılmaz. Token bağlantısı aynı oturumda portal, v6.9 panel ve API çağrılarına taşınır.</p>
    <div><span class="pill">/portal</span><span class="pill">/api/v69/health</span><span class="pill">/api/v69/demo</span><span class="pill">/api/v69/state-fusion</span></div>
    <div class="grid">
      <button onclick="loadJson('/api/v69/health')">v6.9 Health</button>
      <button onclick="loadJson('/api/v69/demo?symbol_count=3')">Sentetik Demo Fusion</button>
      <button onclick="loadJson('/api/v69/state-fusion?limit=8')">Mevcut Scanner State Fusion</button>
      <a class="btn" href="/portal{token_suffix}">Ana Portal</a>
    </div>
    <pre id="out">Bir endpoint seçin.</pre>
  </div>
<script>
const TOKEN={token_json};
function withToken(path){{
  if(!TOKEN) return path;
  const u = new URL(path, window.location.origin);
  if(!u.searchParams.has('token')) u.searchParams.set('token', TOKEN);
  return u.pathname + u.search;
}}
async function loadJson(path){{
  const out=document.getElementById('out');
  const target=withToken(path);
  out.textContent='Yükleniyor: '+target;
  try{{
    const r=await fetch(target, {{headers: {{'X-Colab-API-Token': TOKEN}}}});
    const j=await r.json();
    out.textContent=JSON.stringify(j,null,2);
  }}catch(e){{out.textContent=String(e);}}
}}
</script>
</body>
</html>
"""
    response = HTMLResponse(html)
    if token:
        response.set_cookie("colab_api_token", token, httponly=False, samesite="lax")
    return response
