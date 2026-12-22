# SMT_TestData

Representative dataset to test the notebooks of this module. It is one condition (one medium and one time point) and is meant to check that the pipeline runs, not to reproduce the results of the paper.

## Contents

| Folder | Content | Used by |
| --- | --- | --- |
| `cell_meshes` | One Oufti `.mat` file per series, with the cell meshes | Stage 1 (`OUFTI_DIR`) |
| `tif` | One sub-folder per series with the u-track output, in `TrackingPackage/tracks/Channel_1_tracking_result.mat` | Stage 1 (`UTRACK_ROOT_DIR`) |
| `phase` | Phase-contrast images of each series, used to segment the cells in Oufti | Not read by the notebooks |

The Oufti file and the u-track sub-folder of a series have the same name, which is how the two are matched.

## How to run it

1. Open `sqd_model_selection.ipynb` (stage 1) and, in the **USER SETTINGS** cell, set:

   ```python
   OUFTI_DIR = r"PATH/TO/SMT_TestData/cell_meshes"
   UTRACK_ROOT_DIR = r"PATH/TO/SMT_TestData/tif"
   OUTPUT_DIR = r"PATH/TO/A/NEW/EMPTY/FOLDER"
   ```

2. Check that the acquisition parameters match this dataset:

   ```python
   FRAME_INTERVAL_S = 0.035
   PIXEL_SIZE_NM = 117
   ```

3. Run all the cells. In `OUTPUT_DIR` you should get `tracks_used.csv`, `run_summary.json`, `model_selection_table.csv`, `fitted_parameters.csv` and the two figures.
4. Open `series_report.csv` and check that the `status` column says `ok` for every series.

Stages 2 to 5 need the `OUTPUT_DIR` of stage 1 as their `results_dir`. Stages 2 and 4 compare two media and therefore need more than one condition, so they cannot be run with this dataset alone.
