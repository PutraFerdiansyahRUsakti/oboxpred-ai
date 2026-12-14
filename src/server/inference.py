from collections import defaultdict
from typing import Any

from src.data.config import PEAK_HOURS


def compute_order_features_pure(
    sampled_rows: list[dict[str, Any]],
    order_hour: int,
    current_queue: int,
) -> dict[str, float | int]:
    total_items = len(sampled_rows)
    n_makanan = 0
    n_minuman = 0
    n_paket = 0
    sum_base_time = 0.0
    max_base_time = 0.0
    station_times: dict[str, float] = defaultdict(float)
    sum_complexity = 0.0
    max_complexity = 0
    high_complexity_count = 0
    unique_stations: set[str] = set()
    preprep_count = 0

    stasiun_counts: dict[str, int] = defaultdict(int)
    metode_counts: dict[str, int] = defaultdict(int)
    metode_campur = 0

    for row in sampled_rows:
        tipe = str(row.get("tipe_item", ""))
        stasiun = str(row.get("stasiun", ""))
        metode = str(row.get("metode_masak", ""))
        waktu = float(row.get("waktu_persiapan", 0.0))
        kompleksitas = int(float(row.get("kompleksitas", 1)))
        pre_prep = str(row.get("pre_prep", ""))

        if tipe == "Makanan":
            n_makanan += 1
        elif tipe == "Minuman":
            n_minuman += 1
        elif tipe == "Paket":
            n_paket += 1

        sum_base_time += waktu
        if waktu > max_base_time:
            max_base_time = waktu
        station_times[stasiun] += waktu
        unique_stations.add(stasiun)

        sum_complexity += kompleksitas
        if kompleksitas > max_complexity:
            max_complexity = kompleksitas
        if kompleksitas >= 3:
            high_complexity_count += 1

        if pre_prep == "Ya":
            preprep_count += 1

        stasiun_counts[stasiun] += 1
        metode_counts[metode] += 1
        if metode in ("Campur", "Campuran"):
            metode_campur += 1

    max_station_time = max(station_times.values()) if station_times else 0.0
    avg_complexity = round(sum_complexity / total_items, 2) if total_items > 0 else 0.0

    return {
        "total_items": total_items,
        "n_makanan": n_makanan,
        "n_minuman": n_minuman,
        "n_paket": n_paket,
        "sum_base_time": float(sum_base_time),
        "max_base_time": float(max_base_time),
        "max_station_time": float(max_station_time),
        "avg_complexity": avg_complexity,
        "max_complexity": max_complexity,
        "high_complexity_count": high_complexity_count,
        "unique_stations": len(unique_stations),
        "preprep_count": preprep_count,
        "n_stasiun_fryer": stasiun_counts["Fryer"],
        "n_stasiun_kompor": stasiun_counts["Kompor"],
        "n_stasiun_panggangan": stasiun_counts["Panggangan"],
        "n_stasiun_bar": stasiun_counts["Bar"],
        "n_stasiun_blender": stasiun_counts["Blender"],
        "n_stasiun_mesin_kopi": stasiun_counts["Mesin Kopi"],
        "n_stasiun_beberapa": stasiun_counts["Beberapa"],
        "n_metode_goreng": metode_counts["Goreng"],
        "n_metode_tumis": metode_counts["Tumis"],
        "n_metode_bakar": metode_counts["Bakar/Panggang"],
        "n_metode_rebus": metode_counts["Rebus"],
        "n_metode_espresso": metode_counts["Espresso"],
        "n_metode_blender": metode_counts["Blender"],
        "n_metode_seduh": metode_counts["Seduh"],
        "n_metode_campur": metode_campur,
        "order_hour": int(order_hour),
        "current_queue": int(current_queue),
        "has_preprep": int(preprep_count > 0),
        "is_peak_hour": int(int(order_hour) in PEAK_HOURS),
    }


def predict_ridge_pure(features: dict[str, float | int], weights: dict[str, Any]) -> float:
    num_cols = weights["numeric_features"]
    bin_cols = weights["binary_features"]
    num_medians = weights["num_medians"]
    num_means = weights["num_means"]
    num_scales = weights["num_scales"]
    bin_modes = weights["bin_modes"]
    coef = weights["coef"]
    intercept = float(weights["intercept"])

    x_transformed: list[float] = []
    for idx, col in enumerate(num_cols):
        val = features.get(col)
        v = float(num_medians[idx]) if val is None else float(val)
        scale = float(num_scales[idx])
        scaled = (v - float(num_means[idx])) / scale if scale != 0.0 else 0.0
        x_transformed.append(scaled)

    for idx, col in enumerate(bin_cols):
        val = features.get(col)
        v = float(bin_modes[idx]) if val is None else float(val)
        x_transformed.append(v)

    pred = intercept
    for x_i, w_i in zip(x_transformed, coef):
        pred += x_i * float(w_i)

    return max(1.0, float(pred))
