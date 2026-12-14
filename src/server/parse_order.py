import json
import os
import re

import httpx
from fastapi import APIRouter

from src.server.schemas import ParseOrderRequest, ParseOrderResponse, ResolvedOrderItem
from src.server.state import ensure_loaded, resolve_menu, state

GEMINI_API_URL = (
    "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
)

router = APIRouter()


def _parse_order_fallback(text: str) -> ParseOrderResponse:
    table_match = re.search(r"meja\s*#?\s*(\d+)", text, flags=re.IGNORECASE)
    table_number = int(table_match.group(1)) if table_match else None

    cleaned = re.sub(r"meja\s*#?\s*\d+", "", text, flags=re.IGNORECASE)
    cleaned = re.sub(
        r"\b(pesan|pesen|order|sama|dan|tolong|buat)\b",
        ",",
        cleaned,
        flags=re.IGNORECASE,
    )
    chunks = [c.strip(" .;-") for c in re.split(r"[,;\n]+", cleaned) if c.strip(" .;-")]

    parsed_items: list[ResolvedOrderItem] = []
    unmatched: list[str] = []

    for chunk in chunks:
        qty = 1
        name_part = chunk

        m_front = re.match(
            r"^(\d+)\s*(?:x|porsi|gelas|buah)?\s+(.+)$", chunk, flags=re.IGNORECASE
        )
        m_back = re.match(
            r"^(.+?)\s+(\d+)\s*(?:x|porsi|gelas|buah)?$", chunk, flags=re.IGNORECASE
        )
        if m_front:
            qty = max(1, min(50, int(m_front.group(1))))
            name_part = m_front.group(2).strip()
        elif m_back:
            name_part = m_back.group(1).strip()
            qty = max(1, min(50, int(m_back.group(2))))

        resolved = resolve_menu(name_part)
        if resolved:
            menu_index, menu_id, nama_menu = resolved
            parsed_items.append(
                ResolvedOrderItem(
                    menu_index=menu_index,
                    menu_id=menu_id,
                    nama_menu=nama_menu,
                    qty=qty,
                )
            )
        else:
            unmatched.append(chunk)

    return ParseOrderResponse(
        table_number=table_number,
        items=parsed_items,
        unmatched_text=unmatched,
        source="fallback_rule",
    )


async def _parse_order_with_gemini(text: str) -> ParseOrderResponse:
    ensure_loaded()
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key or api_key == "your_gemini_api_key_here":
        fallback = _parse_order_fallback(text)
        fallback.fallback_reason = "GEMINI_API_KEY belum dikonfigurasi di server."
        return fallback

    model_name = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip()
    menu_list_str = "\n".join(f"- {name}" for name in state["menu_names"])

    system_prompt = (
        "Kamu adalah asisten ekstraksi pesanan restoran OrangeBox Food Corner. "
        "Ubah catatan teks bebas waiter menjadi JSON terstruktur. "
        "Cocokkan setiap menu ke NAMA RESMI dari daftar menu berikut jika jelas merujuk ke menu tersebut "
        "(termasuk singkatan seperti 'nasgor telor' -> 'Nasi Goreng Telur', 'es teh' -> 'Teh Manis/Tawar'). "
        "Jika ada item yang tidak ada di daftar menu, masukkan ke 'unmatched_text'. "
        "Jangan mengarang menu di luar daftar.\n\n"
        f"Daftar menu resmi:\n{menu_list_str}"
    )

    payload = {
        "system_instruction": {"parts": [{"text": system_prompt}]},
        "contents": [{"role": "user", "parts": [{"text": text}]}],
        "generationConfig": {
            "temperature": 0.1,
            "responseMimeType": "application/json",
            "responseSchema": {
                "type": "OBJECT",
                "properties": {
                    "table_number": {"type": "INTEGER", "nullable": True},
                    "items": {
                        "type": "ARRAY",
                        "items": {
                            "type": "OBJECT",
                            "properties": {
                                "nama_menu": {"type": "STRING"},
                                "qty": {"type": "INTEGER"},
                            },
                            "required": ["nama_menu", "qty"],
                        },
                    },
                    "unmatched_text": {
                        "type": "ARRAY",
                        "items": {"type": "STRING"},
                    },
                },
                "required": ["items", "unmatched_text"],
            },
        },
    }

    url = GEMINI_API_URL.format(model=model_name)
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(url, params={"key": api_key}, json=payload)
            resp.raise_for_status()
            data = resp.json()

        raw_json = data["candidates"][0]["content"]["parts"][0]["text"]
        parsed = json.loads(raw_json)
    except Exception as exc:
        fallback = _parse_order_fallback(text)
        fallback.fallback_reason = (
            f"Gemini API tidak tersedia ({type(exc).__name__}), memakai parser cadangan."
        )
        return fallback

    valid_items: list[ResolvedOrderItem] = []
    unmatched = list(parsed.get("unmatched_text", []))

    for item in parsed.get("items", []):
        resolved = resolve_menu(str(item.get("nama_menu", "")))
        qty = max(1, min(50, int(item.get("qty", 1))))
        if resolved:
            menu_index, menu_id, nama_menu = resolved
            valid_items.append(
                ResolvedOrderItem(
                    menu_index=menu_index,
                    menu_id=menu_id,
                    nama_menu=nama_menu,
                    qty=qty,
                )
            )
        elif item.get("nama_menu"):
            unmatched.append(str(item["nama_menu"]))

    return ParseOrderResponse(
        table_number=parsed.get("table_number"),
        items=valid_items,
        unmatched_text=unmatched,
        source="gemini",
    )


@router.post("/parse-order", response_model=ParseOrderResponse)
async def parse_order(req: ParseOrderRequest):
    return await _parse_order_with_gemini(req.text)
