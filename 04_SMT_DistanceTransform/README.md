# 04_SMT_DistanceTransform (Version 2.0)

Jupyter notebooks to analyze single-molecule tracking (SMT) data in bacteria: selection of the number of diffusive states, diffusion coefficients, location of the tracks within the cell, and comparison of mobility between strains.

Trajectories (u-track) and cell meshes (Oufti) are read and filtered once, in stage 1. The other stages use the output of stage 1, so all the analyses are based on the same tracks.

## Files

| Stage | File | Function |
| --- | --- | --- |
| 1 | `sqd_model_selection.ipynb` | Filters the tracks, assigns them to cells, and compares models with 1 to 4 diffusive states (AIC/BIC) |
| 2 | `sqd_bubble_plots.ipynb` | Fits 3 and 4 states, draws the bubble plots, and compares two media |
| 3 | `smt_distance_transform.ipynb` | Classifies tracks as Static, Transient, or Mobile and measures their distance to the cell border |
| 4 | `sqd_null_simulation.ipynb` | Tests whether 3 populations plus localization noise can explain the 4-state fit |
| 4b | `null_simulation_figure.ipynb` | Summary figure of stage 4: the value measured in the real data against the range of the null model |
| 5 | `smt_msd_comparison.ipynb` | Compares the mobility of two strains (D per track, ensemble MSD, and proportion of track states) |
| - | `smt_common.py` | Functions shared by stages 1, 3, and 5. It is not run directly and does not need to be modified |

**Keep all these files in the same folder.** Stages 1, 3, and 5 import `smt_common.py` and stop with an error if it is not next to them.

Run stage 1 first, once per condition. Stages 2 to 5 are independent of each other and can be run in any order. Stage 4b only reads the tables written by stage 4, so the figure can be redrawn in seconds without running the simulations again; it needs every condition of the figure to come from a single run of stage 4.

## Requirements

- Python 3.9+ and Jupyter Notebook or JupyterLab
- `numpy`, `pandas`, `scipy`, `matplotlib`, `seaborn`, `opencv-python`, `openpyxl`

```bash
pip install numpy pandas scipy matplotlib seaborn opencv-python openpyxl notebook
```

## Input data

- **u-track:** one `Channel_1_tracking_result.mat` per series, containing the variable `tracksFinal`.
- **Oufti:** one `.mat` file per series, containing the cell meshes (`cellListN` or `cellList`).

The Oufti file and the u-track folder of a series must have the same name:

```
cell_meshes/                      <- OUFTI_DIR
├── series01.mat
└── series02.mat

utrack_results/                   <- UTRACK_ROOT_DIR
├── series01/TrackingPackage/tracks/Channel_1_tracking_result.mat
└── series02/TrackingPackage/tracks/Channel_1_tracking_result.mat
```

MATLAB v7.3 files cannot be read. Re-save them in MATLAB as v7:

```matlab
load('file.mat'); save('file_v7.mat', 'tracksFinal', '-v7')
```

## How to run

1. Open a notebook and go to the second cell, **USER SETTINGS**. It is the only cell that needs to be edited.
2. Replace every `PATH/TO/...` with your own folder. Keep the `r` before the quotes.
3. Check the parameters listed below.
4. Run all the cells.

### Stage 1: `sqd_model_selection.ipynb`

Each run analyzes **one condition** (one medium and time point). Use a different `OUTPUT_DIR` for each one.

| Setting | What to enter |
| --- | --- |
| `OUFTI_DIR` | Folder with the Oufti `.mat` files |
| `UTRACK_ROOT_DIR` | Folder with one u-track sub-folder per series |
| `OUTPUT_DIR` | Folder for the results of this condition |
| `FRAME_INTERVAL_S` | Time between frames, in seconds |
| `PIXEL_SIZE_NM` | Pixel size of your images, in nm (117 in our data) |
| `MIN_TRACK_LENGTH`, `MAX_TRACK_LENGTH` | Minimum and maximum number of points per track |
| `MIN_LOCALIZATION_ERROR_NM`, `FILTER_MODE` | Optional filter of tracks with a very low localization error |
| `MIN_INSIDE_RATIO` | Minimum fraction of the points of a track that must be inside the cell |
| `COMPARISON_TIME_LABEL`, `COMPARISON_MEDIUM_LABEL` | Time and medium of this condition. **Update them in every run:** they are written in the figure and in its source data |

#### Track filters

Hot pixels can be detected as very long, immobile tracks. Two filters are available to remove them:

- `FILTER_MODE = "both"`: discards a track only if it is longer than `MAX_TRACK_LENGTH` **and** its localization error is below `MIN_LOCALIZATION_ERROR_NM`. Both values must be set.
- `FILTER_MODE = "either"`: discards a track if it meets **any** of the two criteria. With `MIN_LOCALIZATION_ERROR_NM = None`, only the track length is used.

Use the same filters for all the conditions whenever possible. If a condition needs a different filter, report it. The discarded tracks are listed in `excluded_tracks.csv`, and their number per series in `series_report.csv`.

After each run, check `series_report.csv`. Its `status` column shows whether each series was read correctly.

Main outputs:

- `tracks_used.csv` and `run_summary.json`: filtered tracks and settings, required by stages 2 to 5
- `model_selection_table.csv`: AIC, BIC, and their differences for each model
- `fitted_parameters.csv`: D and fraction of each state
- `model_comparison` and `sqd_fit_comparison`: figures (`.svg`, `.png`)

### Stages 2 to 5

| Setting | What to enter |
| --- | --- |
| `CONDITIONS` | One line per condition. `results_dir` is the `OUTPUT_DIR` of stage 1 for that condition |
| `OUTPUT_DIR` | Folder for the results of this notebook |

Additional settings:

- **Stage 2:** the p-values need exactly two media. If you use other media, add their colors to `JD_PALETTES` and `BUBBLE_COLORS`.
- **Stages 3 and 5:** `BINDING_RADIUS_PX` is the confinement radius of each condition, in pixels (radius in nm / pixel size in nm). Each value is written as `radius / pixel size`, for example `94.67 / 117`. Replace both numbers with your own; the pixel size must match `PIXEL_SIZE_NM` of stage 1.
- **Stage 4:** `N_SIMULATIONS` sets the number of simulated datasets. This stage can take from minutes to more than half an hour per condition. If the message `calibration is loose` appears, increase `CALIBRATION_ITERATIONS` and run it again.
- **Stage 4b:** `RESULTS_DIR` is the `OUTPUT_DIR` of stage 4, not of stage 1. `NULL_INTERVAL` sets what the grey bar shows (by default, 95% of the simulated datasets); state the value you choose in the figure legend. `SUBTITLES` writes the line below each panel title; `"auto"` uses the range of the p-values.
- **Stage 5:** `REFERENCE_GROUP` and `COMPARED_GROUP` are the two strains to compare. They must be written exactly as in `CONDITIONS`.

Main outputs:

| Stage | Files |
| --- | --- |
| 2 | `bubble_plot_*states`, `sqd_fit_parameters_*states.csv`, `sqd_comparison_tests_*states.csv` |
| 3 | `graphs/DT_figure_*`, `Individual_Tracks_all_conditions.csv`, `graphs/Statistical_Comparisons_Summary.xlsx` |
| 4 | `null_simulation_summary.csv`, `noise_floor_per_condition.csv`, `null_simulation_results.xlsx` |
| 4b | `null_simulation_summary.svg` and `.png`, `null_simulation_summary_figure_source_data.csv` |
| 5 | `D_boxplot_*`, `EAMSD_*`, `Track_states_*`, `MSD_comparison_source_data.xlsx` |

## Track classification

A track segment is bound when at least 5 consecutive points (`BINDING_MIN_FRAMES`) stay within the confinement radius.

- **Static:** all the points of the track are bound.
- **Transient:** only part of the track is bound.
- **Mobile:** no part of the track is bound.

## Notes

- D is the *apparent* diffusion coefficient. By default, it is not corrected for localization error.
- The distance to the cell border is normalized for each cell from 0 (border) to 255 (the point farthest from the border), in arbitrary units (AU).
- Stage 3 reads the Oufti folder from `run_summary.json`. If you move the data after stage 1, correct `OUFTI_DIR` in that file or run stage 1 again.
