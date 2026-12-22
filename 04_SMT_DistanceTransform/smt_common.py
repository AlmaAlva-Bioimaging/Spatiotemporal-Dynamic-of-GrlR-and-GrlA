"""Shared input/filtering layer of the SMT pipeline.

u-track and Oufti files are read, filtered and assigned to cells ONCE, in stage 1; the other stages use its outputs.
Keep this file in the same folder as the notebooks. There is nothing to modify here.

  1. sqd_model_selection.ipynb     -> reads u-track/Oufti with this module, writes tracks_used.csv + run_summary.json
  2. sqd_bubble_plots.ipynb        -> reads the outputs of stage 1 (does not import this module)
  3. smt_distance_transform.ipynb  -> reads the outputs of stage 1 (+ the Oufti meshes through this module)
  4. sqd_null_simulation.ipynb     -> reads the outputs of stage 1 (does not import this module)
  5. smt_msd_comparison.ipynb      -> reads the outputs of stage 1 through this module

Track filters (applied here, in this order):
  1. fewer than `min_track_length` points            -> discarded
  2. more than `max_track_length` points             -> discarded
  3. mean localization error < `min_loc_error_nm`    -> discarded
     (localization error = u-track fit std of x,y, i.e. dx, dy of tracksCoordAmpCG, averaged over the track)
  4. not assigned to an Oufti cell (if filter_by_cell)
"""
import os
from pathlib import Path

import numpy as np
import pandas as pd
from matplotlib.path import Path as MplPath


def _loadmat(path):
    from scipy.io import loadmat
    try:
        return loadmat(path)
    except NotImplementedError as err:
        raise NotImplementedError(
            f"{path} is a MATLAB v7.3 (HDF5) file, which scipy cannot read. "
            "In MATLAB, re-save it as v7: load('file.mat'); save('file_v7.mat', 'tracksFinal', '-v7')"
        ) from err


def _get_variable(mat, variables, path):
    for name in ([variables] if isinstance(variables, str) else variables):
        if name in mat:
            return mat[name]
    found = [k for k in mat if not k.startswith("__")]
    raise KeyError(f"{path}: none of {variables} found. Variables in the file: {found}")


def _as_matrix(m):
    while isinstance(m, np.ndarray) and m.size and (m.dtype == object or m.ndim > 2):
        m = m.flat[0] if m.dtype == object else m[0]
    return np.atleast_2d(np.asarray(m, dtype=float))


def discover_series(oufti_dir, utrack_root_dir, utrack_subpath):
    oufti_dir = Path(oufti_dir)
    if not oufti_dir.is_dir():
        raise FileNotFoundError(f"OUFTI_DIR does not exist: {oufti_dir}")
    rows = []
    for name in sorted(os.listdir(oufti_dir)):
        if name.lower().endswith(".mat"):
            series = os.path.splitext(name)[0]
            utrack = Path(utrack_root_dir, series, *utrack_subpath)
            rows.append({
                "series": series,
                "oufti_file": str(oufti_dir / name),
                "utrack_file": str(utrack),
                "utrack_found": utrack.exists(),
            })
    if not rows:
        raise FileNotFoundError(f"No .mat files found in OUFTI_DIR: {oufti_dir}")
    return pd.DataFrame(rows)


def read_utrack_mat(path, variable="tracksFinal"):
    raw_tracks = np.atleast_1d(_get_variable(_loadmat(path), variable, path)).flatten()
    ids, frames, xs, ys, sxs, sys_ = [], [], [], [], [], []
    n_failed = n_compound = 0
    for t, trk in enumerate(raw_tracks, start=1):
        try:
            coords = _as_matrix(trk["tracksCoordAmpCG"])
            events = _as_matrix(trk["seqOfEvents"])
            if events.size == 0 or not np.isfinite(events[0, 0]):
                raise ValueError("Invalid seqOfEvents")
            if coords.shape[1] == 0 or coords.shape[1] % 8 != 0:
                raise ValueError(f"Unexpected coords column count: {coords.shape[1]}")
            start_frame = int(round(events[0, 0]))
            n_frames = coords.shape[1] // 8
            n_compound += int(coords.shape[0] > 1)
            frame_idx = np.arange(n_frames)
            for s in range(coords.shape[0]):
                x, y = coords[s, 0::8], coords[s, 1::8]
                ok = np.isfinite(x) & np.isfinite(y)
                if not ok.any():
                    continue
                ids.append(np.full(int(ok.sum()), f"{t}_{s + 1}"))
                frames.append(start_frame + frame_idx[ok])
                xs.append(x[ok])
                ys.append(y[ok])
                sxs.append(coords[s, 4::8][ok])
                sys_.append(coords[s, 5::8][ok])
        except Exception:
            n_failed += 1
    info = {"n_failed": n_failed, "n_compound": int(n_compound)}
    if not ids:
        return pd.DataFrame(columns=["track_id", "frame", "x", "y", "sx", "sy"]), info
    return pd.DataFrame({
        "track_id": np.concatenate(ids),
        "frame": np.concatenate(frames),
        "x": np.concatenate(xs),
        "y": np.concatenate(ys),
        "sx": np.concatenate(sxs),
        "sy": np.concatenate(sys_),
    }), info


def _extract_meshes(obj, out):
    if not isinstance(obj, (np.ndarray, np.void)):
        return
    if (
        isinstance(obj, np.ndarray)
        and obj.ndim == 2
        and obj.shape[1] == 4
        and obj.shape[0] > 5
        and np.issubdtype(obj.dtype, np.number)
    ):
        out.append(obj)
        return
    if obj.dtype.names is not None:
        for name in obj.dtype.names:
            _extract_meshes(obj[name], out)
    elif isinstance(obj, np.ndarray):
        for item in obj.flatten():
            _extract_meshes(item, out)


def read_oufti_polygons(path, variables=("cellListN", "cellList")):
    mat = _loadmat(path)
    meshes = []
    for name in variables:
        if name in mat:
            _extract_meshes(mat[name], meshes)
            if meshes:
                break
    if not meshes:
        found = [k for k in mat if not k.startswith("__")]
        raise ValueError(f"{path}: no cell meshes found in {variables}. Variables in the file: {found}")
    return [np.vstack((m[:, 0:2], m[::-1, 2:4])) for m in meshes]


def assign_tracks_to_cells(tracks, polygons, min_inside_ratio):
    if tracks.empty or not polygons:
        return tracks.assign(cell=pd.Series(dtype=int)).iloc[0:0].reset_index(drop=True)
    xy = tracks[["x", "y"]].to_numpy()
    groups = tracks.groupby("track_id", sort=False).indices
    track_ids = list(groups)
    first_xy = np.array([xy[groups[t][0]] for t in track_ids]).reshape(-1, 2)
    cell_of = np.zeros(len(track_ids), dtype=int)
    best_ratio = np.full(len(track_ids), -1.0, dtype=float)
    for c, poly in enumerate(polygons, start=1):
        x_min, y_min = poly[:, 0].min(), poly[:, 1].min()
        x_max, y_max = poly[:, 0].max(), poly[:, 1].max()
        near = (
            (first_xy[:, 0] >= x_min) & (first_xy[:, 0] <= x_max) &
            (first_xy[:, 1] >= y_min) & (first_xy[:, 1] <= y_max)
        )
        if not near.any():
            continue
        path = MplPath(poly, closed=True)
        near_idx = np.flatnonzero(near)
        starts_inside = near_idx[path.contains_points(first_xy[near_idx])]
        for k in starts_inside:
            ratio = float(path.contains_points(xy[groups[track_ids[k]]]).mean())
            if ratio >= min_inside_ratio - 1e-9 and ratio > best_ratio[k] + 1e-12:
                best_ratio[k] = ratio
                cell_of[k] = c
    cell_by_id = dict(zip(track_ids, cell_of))
    out = tracks.assign(cell=tracks["track_id"].map(cell_by_id))
    return out[out["cell"] > 0].reset_index(drop=True)


def summarize_tracks(tracks, pixel_size_nm):
    t = tracks.sort_values(["track_id", "frame"]).drop_duplicates(subset=["track_id", "frame"])
    g = t.groupby("track_id", sort=False)
    out = g.agg(
        n_points=("frame", "size"),
        first_frame=("frame", "min"),
        last_frame=("frame", "max"),
        sd_x_nm=("x", "std"),
        sd_y_nm=("y", "std"),
    )
    loc = np.sqrt((t["sx"] ** 2 + t["sy"] ** 2) / 2.0) * pixel_size_nm
    out["loc_error_nm"] = loc.groupby(t["track_id"]).mean()
    out[["sd_x_nm", "sd_y_nm"]] *= pixel_size_nm
    step = (t["x"] - g["x"].shift()) ** 2 + (t["y"] - g["y"].shift()) ** 2
    step = (step * (pixel_size_nm / 1000.0) ** 2).where(g["frame"].diff() == 1)
    out["mean_r2_lag1_um2"] = step.groupby(t["track_id"]).mean()
    return out.reset_index()


def load_all_series(series_df, tracks_variable, mesh_variables, filter_by_cell, min_inside_ratio,
                    min_track_length, max_track_length=None, pixel_size_nm=None, min_loc_error_nm=None,
                    filter_mode="either"):
    """pixel_size_nm: nm per pixel of the images; stage 1 passes its PIXEL_SIZE_NM. It is only used to convert the
    localization error to nm, so it is required when min_loc_error_nm is set.

    filter_mode: "either" = discard a track that is too long OR has a too low localization error;
    "both" = discard only tracks that are too long AND have a too low localization error (needs both limits)."""
    if filter_mode not in ("either", "both"):
        raise ValueError(f"filter_mode must be 'either' or 'both', got {filter_mode!r}")
    if min_loc_error_nm is not None and pixel_size_nm is None:
        raise ValueError("pixel_size_nm is required when min_loc_error_nm is set: pass the pixel size of your images.")
    if filter_mode == "both" and (max_track_length is None or min_loc_error_nm is None):
        raise ValueError("filter_mode='both' needs both MAX_TRACK_LENGTH and MIN_LOCALIZATION_ERROR_NM to be set.")
    parts, report, excluded = [], [], []
    for row in series_df.itertuples():
        rec = {
            "series": row.series, "utrack_found": row.utrack_found, "status": "ok",
            "n_tracks_read": 0, "n_compound": 0, "n_read_errors": 0, "n_cells": 0,
            "n_tracks_min_length": 0, "n_tracks_only_too_long": 0, "n_tracks_only_low_loc_error": 0, "n_tracks_both": 0,
            "n_tracks_excluded": 0,
            "n_tracks_kept": 0,
        }
        report.append(rec)
        if not row.utrack_found:
            rec["status"] = "u-track file NOT FOUND"
            continue
        try:
            tracks, info = read_utrack_mat(row.utrack_file, tracks_variable)
            rec.update(
                n_tracks_read=int(tracks["track_id"].nunique()),
                n_compound=info["n_compound"],
                n_read_errors=info["n_failed"],
            )
            tracks = tracks.copy()
            tracks["frame"] = tracks["frame"].round().astype(int)
            tracks = tracks.sort_values(["track_id", "frame"]).drop_duplicates(subset=["track_id", "frame"])
            n_points = tracks.groupby("track_id")["frame"].transform("size")
            tracks = tracks[n_points >= min_track_length]
            rec["n_tracks_min_length"] = int(tracks["track_id"].nunique())

            if max_track_length is not None or min_loc_error_nm is not None:
                summary = summarize_tracks(tracks, pixel_size_nm)
                summary["too_long"] = (summary["n_points"] > max_track_length) if max_track_length is not None else False
                summary["low_loc_error"] = (summary["loc_error_nm"] < min_loc_error_nm) if min_loc_error_nm is not None else False
                summary["excluded"] = (summary["too_long"] & summary["low_loc_error"]) if filter_mode == "both" \
                    else (summary["too_long"] | summary["low_loc_error"])
                summary["reason"] = np.select(
                    [summary["too_long"] & summary["low_loc_error"], summary["too_long"], summary["low_loc_error"]],
                    ["too_long+low_loc_error", "too_long", "low_loc_error"], default="")
                rec["n_tracks_only_too_long"] = int((summary["too_long"] & ~summary["low_loc_error"]).sum())
                rec["n_tracks_only_low_loc_error"] = int((summary["low_loc_error"] & ~summary["too_long"]).sum())
                rec["n_tracks_both"] = int((summary["too_long"] & summary["low_loc_error"]).sum())
                rec["n_tracks_excluded"] = int(summary["excluded"].sum())
                bad = summary[summary["excluded"]].copy()
                if len(bad):
                    bad.insert(0, "series", row.series)
                    excluded.append(bad)
                tracks = tracks[~tracks["track_id"].isin(set(bad["track_id"]))]
            if filter_by_cell:
                polygons = read_oufti_polygons(row.oufti_file, mesh_variables)
                rec["n_cells"] = len(polygons)
                tracks = assign_tracks_to_cells(tracks, polygons, min_inside_ratio)
            else:
                tracks = tracks.assign(cell=0)
        except Exception as err:
            rec["status"] = f"error: {err}"
            continue
        rec["n_tracks_kept"] = int(tracks["track_id"].nunique())
        tracks = tracks.assign(series=row.series)
        tracks["track_id"] = row.series + "|" + tracks["track_id"].astype(str)
        parts.append(tracks)
    report = pd.DataFrame(report)
    excluded = pd.concat(excluded, ignore_index=True) if excluded else pd.DataFrame(columns=[
        "series", "track_id", "n_points", "first_frame", "last_frame", "sd_x_nm", "sd_y_nm",
        "loc_error_nm", "mean_r2_lag1_um2", "too_long", "low_loc_error", "excluded", "reason",
    ])
    if not parts:
        return pd.DataFrame(columns=["series", "cell", "track_id", "frame", "x", "y", "sx", "sy"]), report, excluded
    pooled = pd.concat(parts, ignore_index=True)[["series", "cell", "track_id", "frame", "x", "y", "sx", "sy"]]
    return pooled, report, excluded


def localization_error_summary(tracks, pixel_size_nm):
    """Localization error (nm) reported by u-track (fit std of x,y; mean of both axes) of the tracks given.

    Needs the columns sx, sy (pixels) of tracks_used.csv. Returns one-row summary:
    per localization (mean, sd, median, 5-95 %) and per track (mean of the track means).
    """
    if "sx" not in tracks or "sy" not in tracks:
        return {}
    sig = np.sqrt((tracks["sx"] ** 2 + tracks["sy"] ** 2) / 2.0) * pixel_size_nm
    ok = sig.notna()
    per_track = sig[ok].groupby(tracks.loc[ok, "track_id"]).mean()
    if not ok.any():
        return {}
    return {
        "n_tracks": int(per_track.size), "n_localizations": int(ok.sum()),
        "loc_error_mean_nm": float(sig[ok].mean()), "loc_error_sd_nm": float(sig[ok].std(ddof=1)),
        "loc_error_median_nm": float(sig[ok].median()),
        "loc_error_p5_nm": float(sig[ok].quantile(0.05)), "loc_error_p95_nm": float(sig[ok].quantile(0.95)),
        "per_track_mean_nm": float(per_track.mean()), "per_track_sd_nm": float(per_track.std(ddof=1)),
    }


def read_run_summary(results_dir):
    """Settings written by stage 1 (pixel size, frame interval, Oufti folder, filters...)."""
    import json
    path = Path(results_dir) / "run_summary.json"
    if not path.exists():
        raise FileNotFoundError(f"{path} not found: run stage 1 for this condition first.")
    return json.loads(path.read_text())


def read_tracks_used(results_dir):
    """Filtered tracks of one condition (pixels): series, cell, track_id, frame, x, y."""
    path = Path(results_dir) / "tracks_used.csv"
    if not path.exists():
        raise FileNotFoundError(f"{path} not found: run stage 1 for this condition first.")
    return pd.read_csv(path)
