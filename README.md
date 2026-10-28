<p align="center"><img src="docs/logo.svg" width="128" alt="LongPsych logo"></p>

# LongPsych

English | [中文](README.zh-CN.md)

LongPsych is a desktop workbench for longitudinal analysis in psychology. From a graphical interface it handles data import, variable mapping, Mplus syntax generation, model estimation, output parsing and export of manuscript-ready tables and figures. All analyses run locally on your computer.

Current version: 0.5.0

## Supported models

| Module | Research question | Scope |
|---|---|---|
| CLPM (cross-lagged panel model) | Does X at one wave predict Y at the next wave, and vice versa? | 2–4 constructs, 2–6 waves of continuous scores; optional longitudinal measurement invariance for items, covariates, bootstrap mediation |
| RI-CLPM (random-intercept CLPM) | The same question, after separating stable between-person differences so only within-person fluctuations are examined | 2–4 constructs, 3–6 waves of continuous scores; within-person mediation |
| LGCM (latent growth curve model) | How does a variable change over time, and do people differ in their rate of change? | One construct, 3–8 waves; intercept, linear and quadratic growth; supports individually varying measurement times |
| MLM (multilevel model for diary data) | Within-person predictive relations in diary or experience-sampling data | Random-intercept / random-slope regression, 1-1-1 fixed-slope mediation |
| DSEM (dynamic structural equation model) | How do two variables influence each other within persons in intensive longitudinal data? | Bivariate VAR(1) |

**What is a bivariate VAR(1)?** VAR(1) stands for a first-order vector autoregression. The DSEM module analyses two variables, X and Y, together: each person's X and Y at occasion t are predicted by that person's own X and Y at the previous occasion (t−1). This gives four paths:

- Autoregressive: X → next X, Y → next Y (inertia or carry-over);
- Cross-lagged: X → next Y, Y → next X (which variable predicts the other).

The "1" means the model looks back one measurement interval. The model is estimated with Bayesian estimation in Mplus, separates stable between-person differences from within-person fluctuations, and lets all four lagged paths vary across persons (random slopes). By default the covariances among the random intercepts and random slopes are freely estimated (the McNeish & Hamaker, 2020 default); a simplified model that fixes them to zero is available as an option, and the report states which one was used. Covariates, time trends, mediation and moderation are not included.

The scope and statistical limits of each module are described in detail (in Chinese) in [v0.4详细说明与统计边界.md](docs/v0.4详细说明与统计边界.md).

## Installation

**macOS (11 or later):** download `LongPsych-<version>-mac-arm64.dmg` (Apple silicon) or `-mac-x86_64.dmg` (Intel), open it and drag LongPsych into Applications. If macOS says the developer cannot be verified the first time you open it, right-click LongPsych in Applications, choose "Open" and confirm.

**Windows 10/11:** download and run `LongPsych-<version>-setup.exe` and follow the installer. If SmartScreen appears, click "More info" → "Run anyway".

The installers bundle Python and all dependencies; nothing else needs to be installed.

## Mplus is required

Model estimation, fit indices and indirect effects are computed by [Mplus](https://www.statmodel.com/). LongPsych does not include Mplus; you need your own installation with a licence that supports the chosen model. Without Mplus you can still check data, compute descriptive statistics, generate model syntax and preview the model structure.

LongPsych looks for Mplus in the usual install locations. If it cannot find it, choose the Mplus command-line program on the Run page (usually `/Applications/Mplus/mplus` on Mac and `C:\Program Files\Mplus\Mplus.exe` on Windows).

## Quick start

1. Open LongPsych and choose a module on the home page.
2. Click "Load simulated example" to try the workflow with built-in simulated data (simulated results are not research findings).
3. Import your own CSV or Excel data and complete variable mapping and model settings as prompted.
4. On the Run page, choose Mplus and click "New analysis: run all".
5. Review tables and figures in Results Studio and export the manuscript materials ZIP.

## Interface language (中文 / English)

Use "语言 / Language" at the bottom of the home page to switch between Chinese and English. Reports, tables and figures use the interface language that was active when the analysis was created; existing results do not change if you switch later. For English manuscript materials, switch to English before creating the analysis. Report file names stay `report_zh.html` etc., but their content is in the chosen language.

See [LongPsych数据示例格式.docx](docs/LongPsych数据示例格式.docx) for data format examples (in Chinese) and the [User Guide](docs/LongPsych_User_Guide.html) for full instructions.

## Where results are saved

Each analysis creates a new folder under `Documents/LongPsych/runs` containing a data snapshot, the frozen configuration, Mplus input and output, logs and checksums. You can change the output location in each module.

Run folders contain a snapshot of the raw data, so do not share them publicly. The manuscript materials ZIP contains only statistical tables, figures and draft text, without raw data or IDs.

## Documentation

Each document has an English and a Chinese version; the PDFs are in [docs/pdf](docs/pdf).

- [Quick Start](docs/LongPsych_Quick_Start.html) ([PDF](docs/pdf/LongPsych_Quick_Start.pdf)): a five-minute walk-through with the simulated CLPM example
- [User Guide](docs/LongPsych_User_Guide.html) ([PDF](docs/pdf/LongPsych_User_Guide.pdf)): one chapter per method (CLPM, RI-CLPM, LGCM, DSEM, MLM) and troubleshooting
- [Methods and Technical Reference](docs/LongPsych_Methods_and_Technical_Reference.html) ([PDF](docs/pdf/LongPsych_Methods_and_Technical_Reference.pdf)): model details, checks and reporting

The following are in Chinese:

- [LGCM getting started](docs/LGCM_上手指南.md)
- [MLM diary multilevel model guide](docs/MLM_日记多层模型使用说明.md)
- [Results Studio guide](docs/结果工作台统一说明.md)
- [Validation records](docs/VALIDATION.md), [changelog](docs/CHANGELOG.md)

## Running from source

Requires Python 3.10–3.13 with Tkinter. On macOS double-click `启动_Mac.command`, on Windows double-click `启动_Windows.bat`, or run `python launch.py` in the project folder. On first launch it asks whether to install dependencies.

Run the tests: `python -m unittest discover -s tests`

## Building the installers

- macOS: install Python 3.12 from python.org, then run `packaging/build_mac.sh` to produce `dist/LongPsych-<version>-mac-<arch>.dmg`.
- Windows: install Python 3.12 from python.org (with tcl/tk), run `packaging\build_windows.bat`; with Inno Setup installed, run `iscc packaging\windows_installer.iss` to produce the installer.
- GitHub: on the repository's Actions → build page click "Run workflow", or push a `v*` version tag. `.github/workflows/build.yml` builds the Mac (Apple silicon and Intel) and Windows installers; download them from that run's Artifacts.

The build scripts run the full test suite first and do not package if any test fails. Dependency versions are pinned in `requirements-lock.txt`.

## How to cite

If you use LongPsych in published work, please cite the software and the article:

> Bai, S. (2026). LongPsych: A desktop workbench for longitudinal data analysis in psychology (Version 0.5.0) [Computer software]. South China Normal University. https://doi.org/10.5281/zenodo.XXXXXXX
>
> Bai, S. (in preparation). LongPsych: A desktop workbench for longitudinal data analysis in psychology. Behavior Research Methods.

```bibtex
@software{bai_longpsych_2026,
  author    = {Bai, Shuliang},
  title     = {LongPsych: A desktop workbench for longitudinal data analysis in psychology},
  version   = {0.5.0},
  year      = {2026},
  publisher = {South China Normal University},
  doi       = {10.5281/zenodo.XXXXXXX},
  url       = {https://github.com/shuliang-bai/LongPsych}
}
```

The DOI and the article details are placeholders and will be updated once the software is archived on Zenodo and the article is published. Machine-readable metadata are in [CITATION.cff](CITATION.cff); the home page of the app ("How to cite") and every exported report package (`HOW_TO_CITE.txt`) carry the same text. Because estimation is done by Mplus, please also cite the Mplus version you used.

## License

Copyright (C) 2026 South China Normal University (华南师范大学)

Author: Bai Shuliang (白舒靓), School of Psychology, South China Normal University.

This program is free software, released under the [GNU General Public License v3.0](LICENSE). You may redistribute and modify it under the terms of that licence. This program comes with no warranty. Licences of third-party components are listed in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

Users are responsible for the statistical interpretation of results. The software's checks and warnings do not replace study design, sample-size justification or methodological judgement.
