from src.core.settings import settings
import asyncio
import json
from urllib import error as urllib_error
from urllib import request as urllib_request

async def call_ml_add_embeddings(user_t_id: str) -> dict | None:
    ml_url = settings.ml_url.rstrip("/")
    url = f"{ml_url}/add-embeddings"
    payload = json.dumps({"party_rk": user_t_id}).encode("utf-8")

    req = urllib_request.Request(
        url=url,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    def _do_request() -> str:
        with urllib_request.urlopen(req, timeout=60) as resp:
            return resp.read().decode()

    try:
        raw = await asyncio.to_thread(_do_request)
        return json.loads(raw)
    except Exception as e:
        print("ML request failed:", repr(e))
        return None


async def call_ml_recommendations(source_id: str, ids: list[str], top_k: int) -> dict | None:
    ml_url = settings.ml_url.rstrip("/")
    url = f"{ml_url}/find-nearest"
    payload = json.dumps({"source_party_rk": source_id,
                          "filtered_party_rks": ids,
                          "top_k": top_k}).encode("utf-8")

    req = urllib_request.Request(
        url=url,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    def _do_request() -> str:
        with urllib_request.urlopen(req, timeout=5) as resp:
            return resp.read().decode()

    try:
        raw = await asyncio.to_thread(_do_request)
        return json.loads(raw)
    except Exception as e:
        print("ML request failed:", repr(e))
        return None


async def call_ml_explain(party_rk_a: str, party_rk_b) -> str | None:
    ml_url = settings.ml_url.rstrip("/")
    url = f"{ml_url}/explain"
    payload = json.dumps({"party_rk_a": party_rk_a,
                          "party_rk_b": party_rk_b}).encode("utf-8")

    req = urllib_request.Request(
        url=url,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    def _do_request() -> str:
        with urllib_request.urlopen(req, timeout=5) as resp:
            return resp.read().decode()

    try:
        return await asyncio.to_thread(_do_request)
    except Exception as e:
        print("ML request failed:", repr(e))
        return None


async def call_ml_ice_breakers(party_rk_a: str, party_rk_b) -> dict | str | None:
    ml_url = settings.ml_url.rstrip("/")
    url = f"{ml_url}/icebreakers"
    payload = json.dumps({"party_rk_a": party_rk_a,
                          "party_rk_b": party_rk_b}).encode("utf-8")

    req = urllib_request.Request(
        url=url,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    def _do_request() -> str:
        with urllib_request.urlopen(req, timeout=60) as resp:
            return resp.read().decode()

    try:
        raw = await asyncio.to_thread(_do_request)
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            return raw
    except Exception as e:
        print("ML request failed:", repr(e))
        return None


async def call_ml_top_categories(party_rk: str):
    ml_url = settings.ml_url.rstrip("/")
    url = f"{ml_url}/user-top-categories"
    payload = json.dumps({"party_rk": party_rk}).encode("utf-8")

    req = urllib_request.Request(
        url=url,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    def _do_request() -> str:
        with urllib_request.urlopen(req, timeout=60) as resp:
            return resp.read().decode()

    try:
        raw = await asyncio.to_thread(_do_request)
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            return raw
    except Exception as e:
        print("ML request failed:", repr(e))
        return None
