# Quantitative spatiotemporal analysis pipeline

This repository contains a suite of Python scripts, Jupyter notebooks, and ImageJ/Fiji macros designed to quantify the subcellular localization, spatiotemporal dynamics, diffusive behavior, and colocalization of protein complexes (such as GrlR and GrlA) in enteropathogenic *Escherichia coli* (EPEC).

The computational workflow integrates Mean Shift Super Resolution (MSSR), Euclidean Distance Transform calculations, automated colocalization, spatial metrics (NICD and Proximity AUC), Single-Molecule Tracking (SMT), and diffusion model selection (AIC/BIC) to process high-resolution fluorescence microscopy datasets recursively.

## 📊 Pipeline Architecture & Modules

The repository is organized into four analytical modules. Each folder contains its own detailed `README.md` with specific execution instructions, metadata parsing rules, and expected directory structures.

| Module | Data type | Main output |
| --- | --- | --- |
| `01_EnhancedResolution_DistanceTransform` | Diffraction-limited images | Enhanced-resolution images, normalized intensity profiles |
| `02_JACoP_Colocalization` | Enhanced-resolution images | Pearson's and Manders' coefficients |
| `03_NICD` | Two-channel images | NICD, Proximity AUC |
| `04_SMT_DistanceTransform` | SMT trajectories | Confinement maps, track localization within the cell, number of diffusive states (AIC/BIC), D and fraction per state |

### 📁 01_EnhancedResolution_DistanceTransform (Version 2.0)

**Function:** Image resolution enhancement with MSSR and unbiased Distance Transform analysis.

- Pre-processes diffraction-limited images to isolate individual cells per field of view.
- Automates the batch processing of cropped raw diffraction-limited images using Mean Shift Super Resolution (MSSR).
- Utilizes Python to perform Euclidean Distance Transform calculations directly on the MSSR outputs.
- **V2.0 Update:** Extracts intensity profiles incorporating fluorescence intensity normalization to evaluate relative intensity differences along the bacterial cell, reducing biases caused by varying protein expression levels.

### 📁 02_JACoP_Colocalization

**Function:** Format normalization and automated colocalization.

- **Python Script:** Converts 32-bit floating-point MSSR outputs into quantitative 16-bit multi-channel stacks without distorting absolute fluorescence distributions.
- **Fiji Macro:** Automates batch colocalization analysis utilizing the BIOP JACoP plugin, applying ROI-restricted Otsu thresholding to extract Pearson's and Manders' overlap coefficients.

### 📁 03_NICD

**Function:** Advanced recursive spatial metrics and population-level correlation.

- Recursively traverses hierarchical experimental directories (Strain/Medium/Time) to analyze the spatial behavior of non-overlapping protein fractions.
- Calculates the directed Nearest Inter-Channel Distance (NICD) and computes the non-parametric Proximity Area Under the Curve (AUC) using 32-bit Euclidean Distance Maps via the `NICD_recursive_dataset_v0_7_3.ijm` macro.

### 📁 04_SMT_DistanceTransform (Version 2.0)

**Function:** Distance Transform analysis and diffusion model selection applied to SMT datasets.

*Distance Transform analysis*

- Processes MATLAB-based single-molecule tracking data to classify each trajectory into 'Static', 'Transient', or 'Mobile'.
- Generates confinement maps and performs targeted Euclidean Distance Transform analysis.
- Generates comprehensive KDE plots to identify the location of each track within the cell.

*Diffusion model selection (V2.0 Update)*

- Reads u-track trajectories (`.mat`) and Oufti cell meshes, and keeps only the tracks located inside cells.
- Fits squared displacement (SQD) distributions with 2-, 3-, and 4-state diffusion models and compares them using the Akaike and Bayesian Information Criteria (AIC/BIC).
- Reports the diffusion coefficient (D) and the fraction of molecules in each state, with confidence intervals.
- Generates bubble plots (D on a log scale, bubble size = fraction of molecules) to compare growth media and time points, with permutation-test p-values.

> **Note:** Keep all the scripts and notebooks of this module in the same folder. Input/output paths and acquisition parameters (pixel size, frame interval, localization error) must be set before running.

## 💻 Prerequisites & System Requirements

To ensure full reproducibility, the following software environment is required:

**Image Processing & Macros:**

- Fiji / ImageJ (v1.53 or higher)
- Colocalization: [BIOP JACoP](https://github.com/BIOP/ijp-jacop-b)
- MSSR: [adanog/MSSR](https://github.com/adanog/MSSR)

**SMT input data (module 04):**

- Trajectories generated with [u-track](https://github.com/DanuserLab/u-track)
- Cell meshes generated with [Oufti](https://oufti.org/)

**Python Environment:**

- Python 3.9+
- Required libraries: `numpy`, `pandas`, `scipy`, `matplotlib`, `seaborn`, `tifffile`, `opencv-python`
- Jupyter Notebook or JupyterLab: required for the SMT notebooks (module 04); recommended (or Google Colab) for interactive visualization of the Distance Transform outputs

## 📂 Data Availability

Representative datasets, including raw microscopy and enhanced-resolution images, corresponding ROI sets, and SMT results needed to test these pipelines, are available in each folder. Our complete datasets are publicly available on Zenodo: [Datasets](https://doi.org/10.5281/zenodo.23068141)

## 📝 Citation

If you utilize any of these pipelines or modified portions of this code in your research, please cite the corresponding manuscript:

> Alma Alva, Rogelio Hernández-Tamayo, Carmen Guadarrama, Paúl Hernández-Herrera, Martin Thanbichler, Peter L. Graumann, Christopher Wood, Adán Guerrero, José Luis Puente. *Regulator balance and spatiotemporal organization shape virulence gene activation in enteropathogenic Escherichia coli* (2026). Under review.
