"""CP3 · Chỉ số nguy hiểm TTC, độ bao phủ ô miền vận hành (Coverage) và tác nhân phản ứng (Reactive Agents)."""
from __future__ import annotations

import numpy as np


def min_ttc(gaps_m: np.ndarray, ego_speeds: np.ndarray, lead_speeds: np.ndarray) -> float:
    """Tính thời gian đến va chạm nhỏ nhất (minimum Time-To-Collision, giây) dọc theo một lượt chạy.

    Quy tắc:
        - Nếu mảng rỗng: trả `float("inf")`.
        - Nếu có bất kỳ thời điểm nào `gaps_m <= 0.0`: đã chạm, trả `0.0`.
        - Tại các thời điểm tốc độ tiếp cận `v_close = ego_speeds - lead_speeds > 1e-6`:
          `ttc = gaps_m / v_close`. Các thời điểm không tiến lại gần (`v_close <= 1e-6`) có `ttc = inf`.
        - Trả về giá trị nhỏ nhất của `ttc`.

    Ví dụ: gap = [4.0, 3.0], ego = [2.0, 2.0], lead = [0.5, 0.5] -> v_close = 1.5 -> min_ttc = 3.0 / 1.5 = 2.0 s.
    """
    gaps, ego, lead = (np.asarray(a, dtype=float).ravel() for a in (gaps_m, ego_speeds, lead_speeds))
    if gaps.size == 0:
        return float("inf")
    if gaps.shape != ego.shape or gaps.shape != lead.shape:
        raise ValueError("Các chuỗi gap và vận tốc phải cùng độ dài")
    if np.any(gaps <= 0):
        return 0.0
    closing = ego - lead
    ttc = np.full(gaps.shape, np.inf)
    approaching = closing > 1e-6
    ttc[approaching] = gaps[approaching] / closing[approaching]
    return float(np.min(ttc))


def scenario_grid_coverage(
    log_params: np.ndarray,
    gap_bins: np.ndarray,
    speed_bins: np.ndarray,
) -> dict:
    """Đo độ bao phủ miền vận hành theo số ô tham số có dữ liệu, không đếm tổng số đoạn log.

    Tham số:
        log_params : mảng (N, 2) gồm các cặp `(gap_m, speed_mps)` khai thác từ nhật ký.
        gap_bins   : mảng tăng dần dài G + 1 định nghĩa G khoảng dọc trục khoảng hở.
        speed_bins : mảng tăng dần dài S + 1 định nghĩa S khoảng dọc trục tốc độ.
                     (Dùng quy ước `np.histogram2d`: ô cuối cùng gồm cả biên phải).

    Trả về dict:
        - "total_cells"    : G * S
        - "covered_cells"  : số ô có ít nhất 1 sự kiện trong log
        - "empty_cells"    : số ô chưa có sự kiện nào (cần dựng thêm bằng mô phỏng)
        - "coverage_ratio" : covered_cells / total_cells
    """
    params = np.asarray(log_params, dtype=float)
    gb, sb = np.asarray(gap_bins, dtype=float), np.asarray(speed_bins, dtype=float)
    if gb.ndim != 1 or sb.ndim != 1 or len(gb) < 2 or len(sb) < 2:
        raise ValueError("Mỗi bộ bins cần ít nhất hai biên")
    if params.size == 0:
        counts = np.zeros((len(gb)-1, len(sb)-1), dtype=int)
    else:
        if params.ndim != 2 or params.shape[1] != 2:
            raise ValueError("log_params phải có dạng (N, 2)")
        counts, _, _ = np.histogram2d(params[:, 0], params[:, 1], bins=(gb, sb))
    total, covered = int((len(gb)-1)*(len(sb)-1)), int(np.count_nonzero(counts))
    return {"total_cells": total, "covered_cells": covered, "empty_cells": total-covered,
            "coverage_ratio": covered/total if total else 0.0}


def compare_agent_modes(replay_episodes: list[dict], reactive_episodes: list[dict]) -> dict:
    """So sánh kết luận vòng kín khi xe/người phía sau phát lại cứng (replay) so với biết phản ứng (reactive).

    Mỗi phần tử trong danh sách là kết quả trả về từ `lib.sim.run_episode`.
    Trả về dict:
        - "n_episodes"                   : tổng số lượt
        - "replay_total_collisions"      : số lượt có `collided == True` ở chế độ replay
        - "replay_rear_collisions"       : số lượt có `rear_collision == True` ở chế độ replay
        - "reactive_total_collisions"    : số lượt có `collided == True` ở chế độ reactive
        - "reactive_rear_collisions"     : số lượt có `rear_collision == True` ở chế độ reactive
        - "false_rear_collisions_removed": `replay_rear_collisions - reactive_rear_collisions`
    """
    n = min(len(replay_episodes), len(reactive_episodes))
    replay_episodes, reactive_episodes = replay_episodes[:n], reactive_episodes[:n]
    rtot = sum(bool(e.get("collided", False)) for e in replay_episodes)
    rrear = sum(bool(e.get("rear_collision", False)) for e in replay_episodes)
    atot = sum(bool(e.get("collided", False)) for e in reactive_episodes)
    arear = sum(bool(e.get("rear_collision", False)) for e in reactive_episodes)
    return {"n_episodes": n, "replay_total_collisions": rtot, "replay_rear_collisions": rrear,
            "reactive_total_collisions": atot, "reactive_rear_collisions": arear,
            "false_rear_collisions_removed": rrear-arear}


def find_failure_boundary(
    planner: str,
    gaps_grid: np.ndarray,
    delays_ms: np.ndarray,
    run_episode_fn,
) -> dict:
    """Quét lưới kịch bản 2 chiều `(delay_ms × gap_cut)` trực tiếp trên trình mô phỏng để tìm biên an toàn.

    Với mỗi mức độ trễ `d_ms` trong `delays_ms` và mỗi khoảng hở `g` trong `gaps_grid` (đã sắp xếp tăng dần):
        Chạy `run_episode_fn(planner, {"v_init": 1.85, "t_cut": 2.0, "gap_cut": float(g), "v_lead": 0.05}, extra_delay_s=d_ms / 1000.0)`.
    Định nghĩa **biên khoảng hở an toàn tối thiểu `gap_crit(d_ms)`**:
        Là giá trị `g` NHỎ NHẤT trong `gaps_grid` sao cho TẤT CẢ các ô có khoảng hở `>= g` ở cùng mức `d_ms`
        đều không va chạm (`collided == False`). Nếu ngay cả khoảng hở lớn nhất cũng va chạm thì ghi `float("inf")`.

    Trả về dict:
        - "crash_matrix"   : mảng (len(delays_ms), len(gaps_grid)) gồm 1.0 (va chạm) và 0.0 (an toàn)
        - "crash_rate"     : tỷ lệ ô va chạm trên toàn lưới
        - "critical_gaps"  : list[float] dài len(delays_ms) chứa `gap_crit` ứng với từng mức trễ
    """
    gaps, delays = np.asarray(gaps_grid, dtype=float), np.asarray(delays_ms, dtype=float)
    matrix = np.zeros((len(delays), len(gaps)), dtype=float)
    critical = []
    for i, delay in enumerate(delays):
        for j, gap in enumerate(gaps):
            ep = run_episode_fn(planner, {"v_init": 1.85, "t_cut": 2.0,
                 "gap_cut": float(gap), "v_lead": 0.05}, extra_delay_s=float(delay)/1000.0)
            matrix[i, j] = float(bool(ep.get("collided", False)))
        safe_suffix = np.logical_and.accumulate(matrix[i, ::-1] == 0)[::-1]
        indices = np.flatnonzero(safe_suffix)
        critical.append(float(gaps[indices[0]]) if indices.size else float("inf"))
    return {"crash_matrix": matrix, "crash_rate": float(np.mean(matrix)) if matrix.size else 0.0,
            "critical_gaps": critical}
