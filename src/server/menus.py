from fastapi import APIRouter, Query

from src.server.state import ensure_loaded, state

router = APIRouter()


@router.get("/menus")
async def list_menus(
    kategori: str | None = Query(default=None, description="Filter berdasarkan kategori menu"),
    search: str | None = Query(default=None, description="Cari berdasarkan nama menu"),
):
    ensure_loaded()
    rows = state["menu_rows"]
    if kategori:
        k_lower = kategori.lower().strip()
        rows = [r for r in rows if r["kategori"].lower() == k_lower]
    if search:
        s_lower = search.strip().lower()
        rows = [r for r in rows if s_lower in r["nama_menu"].lower()]

    cols = (
        "menu_index",
        "menu_id",
        "kategori",
        "nama_menu",
        "tipe_item",
        "stasiun",
        "metode_masak",
        "waktu_persiapan",
    )
    return {
        "total": len(rows),
        "menus": [{c: r[c] for c in cols} for r in rows],
    }
