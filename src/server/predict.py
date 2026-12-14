from fastapi import APIRouter, HTTPException

from src.server.inference import compute_order_features_pure, predict_ridge_pure
from src.server.schemas import (
    EstimatedRange,
    PredictRequest,
    PredictResponse,
    ResolvedOrderItem,
)
from src.server.state import ensure_loaded, resolve_menu, state

router = APIRouter()


@router.post("/predict-prep-time", response_model=PredictResponse)
async def predict_prep_time(req: PredictRequest):
    ensure_loaded()
    expanded_rows = []
    matched_items: list[ResolvedOrderItem] = []
    unknown_items: list[str] = []
    menu_by_index = {r["menu_index"]: r for r in state["menu_rows"]}

    for item in req.items:
        ident: int | str = (
            item.menu_index
            if item.menu_index is not None
            else (item.menu_id or item.nama_menu or "").strip()
        )
        resolved = resolve_menu(ident)
        if resolved and resolved[0] in menu_by_index:
            menu_index, menu_id, nama_menu = resolved
            matched_items.append(
                ResolvedOrderItem(
                    menu_index=menu_index,
                    menu_id=menu_id,
                    nama_menu=nama_menu,
                    qty=item.qty,
                )
            )
            row = menu_by_index[menu_index]
            expanded_rows.extend([row] * item.qty)
        else:
            unknown_items.append(str(ident))

    if not expanded_rows:
        raise HTTPException(
            status_code=400,
            detail={
                "message": "Tidak ada menu valid yang ditemukan dalam pesanan.",
                "unknown_items": unknown_items,
            },
        )

    features = compute_order_features_pure(
        expanded_rows,
        order_hour=req.order_hour,
        current_queue=req.current_queue,
    )
    weights = state["weights"]
    pred = predict_ridge_pure(features, weights)
    rounded = round(pred, 1)

    return PredictResponse(
        estimated_minutes=rounded,
        estimated_range=EstimatedRange(
            min=max(1, int(round(rounded - 2))),
            max=int(round(rounded + 2)),
        ),
        total_items=len(expanded_rows),
        matched_items=matched_items,
        unknown_items=unknown_items,
        model_used=weights.get("model_name", "Ridge"),
    )
