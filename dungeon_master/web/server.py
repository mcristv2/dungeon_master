"""
Local web UI server.

Run from repo root::

  pip install -r requirements-web.txt
  python -m dungeon_master.web.server

Open http://127.0.0.1:8765/
"""

from __future__ import annotations

from pathlib import Path
from typing import Any
from urllib.parse import unquote

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from dungeon_master.config import ORIGINALS_DIR
from dungeon_master.web import originals_catalog, session_store

STATIC = Path(__file__).resolve().parent / "static"

app = FastAPI(title="Dungeon Master Studio", version="0.1.0")


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/originals")
def api_originals_list() -> dict[str, Any]:
    """List viewable files (PDF, images, HTML) under ``data/originals``."""
    return {
        "root": str(ORIGINALS_DIR.resolve()),
        "assets": originals_catalog.scan_originals(),
    }


@app.get("/originals/view")
def originals_view(path: str) -> FileResponse:
    """Serve a single file from ``data/originals`` (path is URL-encoded relative POSIX path)."""
    try:
        full = originals_catalog.resolve_original(unquote(path))
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e)) from e
    return FileResponse(
        full,
        media_type=originals_catalog.media_type(full),
        filename=full.name,
        content_disposition_type="inline",
    )


@app.get("/api/session")
def get_session() -> dict[str, Any]:
    return session_store.load_session()


class SessionPatch(BaseModel):
    session: dict[str, Any]


@app.put("/api/session")
def put_session(body: SessionPatch) -> dict[str, Any]:
    session_store.save_session(body.session)
    return session_store.load_session()


@app.get("/api/worldbooks/{game_system}")
def worldbooks(game_system: str) -> dict[str, Any]:
    return session_store.list_worldbook_roots(game_system)


class NewPC(BaseModel):
    name: str = ""
    concept: str = ""
    game_system: str = "adnd2e"


@app.post("/api/party/add")
def party_add(body: NewPC) -> dict[str, Any]:
    s = session_store.load_session()
    pc = session_store.new_pc_stub(body.game_system, body.name, body.concept)
    party = list(s.get("party") or [])
    party.append(pc)
    s["party"] = party
    session_store.save_session(s)
    return pc


class UpdatePC(BaseModel):
    character_id: str
    patch: dict[str, Any] = Field(default_factory=dict)


@app.patch("/api/party/pc")
def party_patch(body: UpdatePC) -> dict[str, Any]:
    s = session_store.load_session()
    party = list(s.get("party") or [])
    for i, pc in enumerate(party):
        if pc.get("character_id") == body.character_id:
            merged = session_store.deep_merge(pc, body.patch)
            if "sheet" in body.patch:
                merged["sheet"] = body.patch["sheet"]
            party[i] = merged
            s["party"] = party
            session_store.save_session(s)
            return merged
    raise HTTPException(status_code=404, detail="PC not found")


@app.delete("/api/party/pc/{character_id}")
def party_delete(character_id: str) -> dict[str, str]:
    s = session_store.load_session()
    party = [p for p in (s.get("party") or []) if p.get("character_id") != character_id]
    if len(party) == len(s.get("party") or []):
        raise HTTPException(status_code=404, detail="PC not found")
    s["party"] = party
    session_store.save_session(s)
    return {"ok": "true"}


class AddNPCSample(BaseModel):
    name: str = ""
    role: str = ""
    game_system: str = "adnd2e"


@app.post("/api/npc/samples/add")
def npc_sample_add(body: AddNPCSample) -> dict[str, Any]:
    s = session_store.load_session()
    npc = session_store.new_npc_sample(body.game_system, body.name, body.role)
    nb = s.get("npc") or {}
    if nb.get("accent_template"):
        npc.setdefault("voice_notes", {})["accent"] = str(nb["accent_template"])
    if nb.get("personality_template"):
        npc.setdefault("voice_notes", {})["personality_cues"] = str(nb["personality_template"])
    samples = list(s.get("npc", {}).get("samples") or [])
    samples.append(npc)
    s.setdefault("npc", {})["samples"] = samples
    session_store.save_session(s)
    return npc


@app.delete("/api/npc/samples/{npc_id}")
def npc_sample_delete(npc_id: str) -> dict[str, str]:
    s = session_store.load_session()
    samples = [n for n in (s.get("npc", {}).get("samples") or []) if n.get("npc_id") != npc_id]
    if len(samples) == len(s.get("npc", {}).get("samples") or []):
        raise HTTPException(status_code=404, detail="sample not found")
    s.setdefault("npc", {})["samples"] = samples
    session_store.save_session(s)
    return {"ok": "true"}


class Purchase(BaseModel):
    character_id: str
    item_id: str
    quantity: int = 1


@app.post("/api/shop/purchase")
def shop_purchase(body: Purchase) -> dict[str, Any]:
    if body.quantity < 1:
        raise HTTPException(status_code=400, detail="quantity must be >= 1")
    s = session_store.load_session()
    catalog = {c["id"]: c for c in s.get("catalog") or [] if "id" in c}
    item = catalog.get(body.item_id)
    if not item:
        raise HTTPException(status_code=404, detail="item not in catalog")

    party = s.get("party") or []
    pc = next((p for p in party if p.get("character_id") == body.character_id), None)
    if not pc:
        raise HTTPException(status_code=404, detail="PC not found")

    gs = (s.get("game") or {}).get("system") or "adnd2e"
    sheet = pc.setdefault("sheet", {})
    ext = sheet.setdefault("extensions", {})
    wallet = ext.setdefault("wallet", {"gp": 0, "credits": 0})

    price_gp = int(item.get("price_gp") or 0)
    price_cr = int(item.get("price_credits") or 0)
    if gs == "rifts" and price_cr > 0:
        total = price_cr * body.quantity
        if wallet.get("credits", 0) < total:
            raise HTTPException(status_code=400, detail="not enough credits")
        wallet["credits"] = int(wallet["credits"]) - total
    else:
        total = price_gp * body.quantity
        if wallet.get("gp", 0) < total:
            raise HTTPException(status_code=400, detail="not enough gp")
        wallet["gp"] = int(wallet["gp"]) - total

    inv = sheet.setdefault("inventory", [])
    label = f"{item['name']} x{body.quantity}"
    inv.append(label)

    session_store.save_session(s)
    return {"pc": pc, "spent": total, "currency": "credits" if gs == "rifts" and price_cr > 0 else "gp"}


class SellOffer(BaseModel):
    character_id: str
    inventory_line: str
    declared_value_gp: float = 10.0


@app.post("/api/shopkeeper/appraise")
def shopkeeper_appraise(body: SellOffer) -> dict[str, Any]:
    s = session_store.load_session()
    sk = s.get("shopkeeper") or {}
    rate = float(sk.get("current_buy_rate") or 0.4)
    charm = float(sk.get("charm_bonus") or 0)
    eff = min(float(sk.get("buy_rate_max") or 0.58), rate + charm)
    offer = max(1, int(body.declared_value_gp * eff))
    return {
        "shopkeeper": sk.get("name"),
        "offer_gp": offer,
        "effective_rate": round(eff, 3),
        "item": body.inventory_line,
    }


class Barter(BaseModel):
    character_id: str
    inventory_line: str
    declared_value_gp: float
    player_ask_gp: int


@app.post("/api/shopkeeper/barter")
def shopkeeper_barter(body: Barter) -> dict[str, Any]:
    s = session_store.load_session()
    sk = dict(s.get("shopkeeper") or {})
    rate = float(sk.get("current_buy_rate") or 0.4)
    mx = float(sk.get("buy_rate_max") or 0.58)
    step = float(sk.get("barter_step") or 0.04)
    mn = float(sk.get("buy_rate_min") or 0.35)

    fair = max(1, int(body.declared_value_gp * rate))
    cap = max(1, int(body.declared_value_gp * mx))
    ask = int(body.player_ask_gp)
    line = body.inventory_line.strip()

    if ask <= fair:
        # accept lowball from shopkeeper POV — still pay what they asked
        paid = max(1, ask)
        msg = f"{sk.get('name', 'Shopkeeper')} shrugs. \"Fine—{paid} gp and we're done.\""
    elif ask <= cap:
        paid = ask
        sk["current_buy_rate"] = min(mx, rate + step)
        msg = (
            f"{sk.get('name', 'Shopkeeper')} counts coins slowly. "
            f"\"{paid} gp. Don't tell the tax collectors.\""
        )
    else:
        new_rate = max(mn, rate - step * 0.5)
        sk["current_buy_rate"] = new_rate
        counter = max(1, int(body.declared_value_gp * new_rate))
        paid = 0
        msg = (
            f"{sk.get('name', 'Shopkeeper')} scoffs. \"I'd go {counter} gp, not a copper more today.\" "
            "Try again or walk."
        )

    if paid > 0:
        party = s.get("party") or []
        pc = next((p for p in party if p.get("character_id") == body.character_id), None)
        if not pc:
            raise HTTPException(status_code=404, detail="PC not found")
        sheet = pc.setdefault("sheet", {})
        inv = sheet.setdefault("inventory", [])
        if line not in inv:
            raise HTTPException(status_code=400, detail="inventory line not found on PC")
        inv.remove(line)
        ext = sheet.setdefault("extensions", {})
        wallet = ext.setdefault("wallet", {"gp": 0, "credits": 0})
        wallet["gp"] = int(wallet.get("gp", 0)) + paid
        s["shopkeeper"] = sk
        session_store.save_session(s)

    return {"message": msg, "paid_gp": paid, "shopkeeper_state": sk}


@app.post("/api/shopkeeper/reset-rate")
def shopkeeper_reset_rate() -> dict[str, Any]:
    s = session_store.load_session()
    sk = s.setdefault("shopkeeper", {})
    sk["current_buy_rate"] = sk.get("buy_rate_min", 0.35)
    session_store.save_session(s)
    return sk


# --- static pages ---


def _html(name: str) -> FileResponse:
    path = STATIC / name
    if not path.is_file():
        raise HTTPException(status_code=404)
    return FileResponse(path, media_type="text/html; charset=utf-8")


@app.get("/")
def page_index() -> FileResponse:
    return _html("index.html")


@app.get("/dm")
def page_dm() -> FileResponse:
    return _html("dm.html")


@app.get("/rules")
def page_rules() -> FileResponse:
    return _html("rules.html")


@app.get("/npcs")
def page_npcs() -> FileResponse:
    return _html("npcs.html")


@app.get("/characters")
def page_characters() -> FileResponse:
    return _html("characters.html")


@app.get("/store")
def page_store() -> FileResponse:
    return _html("store.html")


@app.get("/shopkeeper")
def page_shopkeeper() -> FileResponse:
    return _html("shopkeeper.html")


@app.get("/gallery")
def page_gallery() -> FileResponse:
    return _html("gallery.html")


app.mount("/static", StaticFiles(directory=str(STATIC)), name="static")


def main() -> None:
    import uvicorn

    uvicorn.run(
        "dungeon_master.web.server:app",
        host="127.0.0.1",
        port=8765,
        reload=False,
    )


if __name__ == "__main__":
    main()
