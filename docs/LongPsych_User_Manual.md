# LongPsych User Manual

Version: LongPsych 0.5.0, with local CLPM, RI-CLPM, LGCM, MLM (diary multilevel models) and bivariate DSEM. Last updated: 2026-10-27.

> This manual describes what the software does now, not planned features. LongPsych produces traceable analysis drafts. "The run finished", "the automatic checks passed" and "the research conclusion holds" are different things. All bundled examples use simulated data.

How this manual is organized: chapters 1–3 apply to every module (choosing a method, installation, common steps). Chapters 4–8 each cover one method, from the first trial run through the settings to reading the results. Chapter 9 onward covers shared topics: checking output, files, troubleshooting, export and writing up.

## 1 Choose a method: what is your question?

| Research question | Module | Data supported in this version | What you interpret | See |
| --- | --- | --- | --- | --- |
| In multi-wave survey data, does one variable predict another variable at the next wave? | CLPM | 2–4 constructs, 2–6 waves, continuous composite scores | Longitudinal prediction that still includes between-person differences | Ch. 4 |
| After accounting for stable individual differences, does a person's deviation from their own level predict their deviation at the next wave? | RI-CLPM | 2–4 constructs, 3–6 waves, continuous composite scores | Within-person lagged effects, with stable between-person components modelled separately | Ch. 5 |
| How does a psychological variable develop on average, and do people grow differently? | LGCM | One construct, 3–8 waves, continuous composite scores | Initial/reference level, linear and quadratic growth | Ch. 6 |
| With daily or more intensive repeated measures, what are the within-person dynamics and how do they differ across people? | DSEM | Two variables, long format, a shared planned time grid, lag 1 | Average random lagged slopes, on the raw score scale | Ch. 7 |
| In diary data, how are same-day X and Y (or X→M→Y) related within and between persons? | MLM | Continuous diary data in long format: X, Y, plus M for mediation | Within- and between-person coefficients, same-day indirect effects | Ch. 8 |

The minimum number of waves in the table is what the software needs to run. Whether the sample size, model identification and statistical power are adequate is still for the researcher to judge. Do not switch research questions because one module gives significant results more easily, and do not treat RI-CLPM within-person effects as the same parameter as CLPM coefficients.

## 2 Installation, startup and requirements

### 2.1 Install and start

Mac: open the installer (.dmg), drag LongPsych into Applications, then open it from Applications. Windows: run the installer (LongPsych-version-setup.exe) and open the program from the Start menu or the desktop shortcut. Choose a module on the home page. Results are saved by default in Documents/LongPsych/runs; you can change this in each module's output location. If an older version is already open, save what you need, finish any run, then close and restart; updated files do not replace an interface that is already running.

The installers include Python and all analysis dependencies, so nothing else needs to be installed. To run from source (double-click "启动_Mac.command" or "启动_Windows.bat"), you need Python 3.10 or later with Tk; the launcher offers to install missing dependencies.

### 2.2 Set up Mplus

Preparing data and viewing existing reports do not require Mplus. Estimation requires a working Mplus installation and a suitable licence on this computer. Which modules can estimate depends on your Mplus version and licence, not just on having Mplus installed.

On a Mac the program is typically `/Applications/Mplus/mplus`; choose the actual location on your computer. On Windows, choose the Mplus executable. Do not choose a `.inp` or `.out` file, a folder or an application shortcut as the Mplus program.

## 3 Common steps: what works the same in every module

### 3.1 First use: five steps

1. On the home page, choose the module that matches your research question (see the table in chapter 1).
2. On the "1 Data" page, click "Load simulated example". You do not need your own data yet.
3. Click through the step pages at the top and check the settings filled in for you. The first time, you can keep all defaults.
4. On the "5 Run & fit" page, choose the Mplus program and click "New analysis: run all".
5. View tables, figures and the draft report in "6 Results Studio", then review and export on "7 Review & export".

After one walk-through, import your own data. Step-by-step trial runs for each module are in the first section of chapters 4–8.

### 3.2 The seven steps

| Page | What you do | What you should see |
| --- | --- | --- |
| 1 Data | Choose the file, format and data type; load or check the data | Column names and file location; LGCM also has a data-quality sub-page |
| 2 Variable mapping | Map constructs, waves, composite scores and times | An explicit column for every wave, not a guess by the software |
| 3 Measurement quality | Choose the checks that are supported for your data (items or scores only) | CFA for CLPM/RI-CLPM; α and stability for LGCM, which are not invariance tests |
| 4 Model setup | Choose parameters and constraints you can justify | Model scope, estimator, candidates or mediation settings |
| 5 Run & fit | Prepare, estimate, report, read the log | Current stage, files and reasons for failure; a normal finish still needs diagnostics |
| 6 Results Studio | Read tables, figures, reports and technical details | Results views, not raw CSV or JSON |
| 7 Review & export | Record checks and export materials | Manual sign-off cannot override a failed automatic check; the report package contains no raw person-level data |

CLPM, RI-CLPM, LGCM and MLM use these seven steps. LGCM puts "Data quality checks" on a sub-tab of the data page and splits review and export into two sub-tabs of page 7. DSEM uses five steps: 1 Data & variables, 2 Demographics, 3 Run & fit, 4 Results Studio, 5 Review & export.

Use "Back to home" at the top of a module to switch modules; you cannot leave while a run is in progress. Long forms scroll with the scrollbar on the right, and tables scroll horizontally.

### 3.3 Data format: wide and long

CLPM, RI-CLPM, LGCM and MLM accept CSV and `.xlsx`. For Excel, enter the sheet name or its 0-based index. The DSEM interface uses CSV in long format. Column names must be unique. Do not use merged cells, second header rows or a "total" row at the bottom as data.

Wide format: one row per person, one column per wave for each composite score, e.g. ID, X_T1, X_T2, X_T3; add Y_T1 and so on for more constructs. IDs must be unique; store them as text to keep leading zeros. Compute composite scores beforehand with the correct scoring rules.

Long format: one row per person per wave, e.g. ID, wave, X, Y. Each ID–wave combination must be unique. Missing waves can be left blank, but do not relabel a later wave as an earlier one. Wave codes must match what you enter in the interface exactly: if the data use 1, 2, 3, do not enter T1, T2, T3 without converting.

### 3.4 Items and categorical variables

Item columns and composite-score columns play different roles. Recode reverse-scored items first and check that item wording and order match across waves. Modelling items as continuous does not mean the software supports threshold models for every ordinal scale.

Code categorical covariates numerically or as dummies beforehand. Entering a multi-category variable as 1, 2, 3 implies a linear numeric relationship and does not give three-group comparisons. Category percentages in the demographics table are not the same as the coding used in the model.

### 3.5 Missing values

Blank cells are treated as missing. Other missing codes such as -999 must be entered explicitly; do not declare a valid score of 0 as missing. The internal code -999999 cannot be used as a valid score. Fix text that cannot be converted to numbers, infinite values and wrong column mappings first.

Likelihood-based handling of missing data does not fill in scores and does not prove MAR. Missing covariates and missing outcomes may be handled differently; see each module's chapter.

### 3.6 Measurement quality: four kinds of evidence

| Evidence | Question it answers | What it does not show |
| --- | --- | --- |
| Score distributions, missingness, theoretical range | Are there obvious scoring or data problems? | Reliability, dimensionality or causality |
| Cronbach's α | How internally consistent are the items in this sample with this scoring? | Unidimensionality, validity or equivalence across waves on its own |
| Cross-wave score correlations | How strongly are rank orders related across waves? | Internal consistency or measurement invariance |
| Longitudinal CFA invariance | Are the structure, loadings and intercept constraints supported? | A causal reading of the structural model, or every assumption |

For the checks each module offers, see CLPM (4.3) and LGCM (6.3).

## 4 CLPM: cross-lagged panel model

### 4.1 First trial run

1. Choose CLPM on the home page and click "Load simulated example" on the data page.
2. On "Variable mapping", check the three constructs × three waves of composite scores; do not map item columns as composite scores.
3. To try the score-only model, leave item CFA unticked on the measurement-quality page. To try the CFA, confirm the continuous items and how they correspond across waves.
4. In model setup keep MLR and no mediation. On the run page choose Mplus and click "New analysis: run all".
5. In Results Studio, look at the descriptives, fit, direct effects and figures, then open the report.

### 4.2 Constructs, waves and covariates

Supports 2–4 continuous composite-score constructs and 2–6 waves. Each later construct is regressed on all constructs at the previous wave; baseline covariances and later concurrent residual covariances are freely estimated.

Covariate scope "baseline" means covariates predict only the baseline scores; "all" means they predict the scores at every wave. Choose according to theory and design, not because one option gives more significant results. Covariates are fixed predictors and cases missing them are excluded explicitly; this differs from the likelihood handling of missing scores.

### 4.3 Measurement quality: choosing item CFA

Scores only: leave item CFA unticked and report that invariance was not tested. Continuous items: at least 3 items per construct, with the same number and meaning of items at each wave, modelled as continuous indicators and mapped wave by wave.

The program estimates configural (same structure), metric (equal loadings) and scalar (also equal intercepts) models in turn. Residual correlations of the same item across waves are an optional theoretical assumption, not a button for better fit.

The default thresholds, a CFI drop of 0.01 and an RMSEA increase of 0.015, are adjustable reminders. A green indicator alone does not justify writing "invariance was demonstrated"; also consider the model definition, fit, parameters, warnings and theory. A separate item CFA does not turn a composite-score CLPM/RI-CLPM into a multiple-indicator latent structural model.

### 4.4 ML, MLR and equality constraints

Without bootstrap mediation you can use MLR; its robustness does not fix a wrong model or wrong coding. To use bootstrap mediation in this version, choose ML explicitly.

"Constrain same-direction autoregressive paths equal across intervals" and "Constrain same-direction cross-lagged paths equal across intervals" require at least 3 equally spaced waves in this version. The constraints equate unstandardized coefficients; they do not make standardized coefficients equal, and they do not set X→Y equal to Y→X.

Good overall fit is not evidence of causal direction. CLPM usually cannot fully separate stable between-person differences from within-person deviations, so its coefficients cannot be read as "what happens after a person is higher than usual". For that interpretation, use RI-CLPM (chapter 5).

### 4.5 Longitudinal mediation and bootstrap

In model setup, add three-wave paths in advance, such as T1 X → T2 M → T3 Y, choose ML and set the number of bootstrap draws (default 2000, adjustable from 200 to 50000). This section also applies to RI-CLPM, where three-wave indirect effects are limited to within-person paths.

This version reads Mplus percentile bootstrap intervals. Two significant paths, ordinary Wald intervals or a hand-computed product cannot replace the bootstrap interval of a requested indirect effect.

The message "Bootstrap intervals for the specified mediation (standardized/unstandardized) were not extracted; mediation conclusions stopped" means the required evidence was not fully read. It does not mean there is no mediation. Check in this order:

1. Did Mplus terminate normally? Are there errors or key warnings?
2. Was ML used, and does the number of completed draws match the number requested?
3. Does the `.out` belong to this frozen project? Do the source, mediator, outcome and waves match?
4. Do both the effect and its interval exist on both scales?
5. Has the output version or section format changed? Keep the original output for troubleshooting.

Cases where Mplus prints only an abbreviated Indirect section are handled: a path is mapped only when the input syntax identifies a specific mediation path unambiguously; mediators are never guessed from the end points. Do not fill in zeros, remove source information or present the total indirect effect as a specific path to make the message go away.

### 4.6 Results and path diagrams

Descriptives, measurement, fit, direct and indirect effects are in the corresponding sections of Results Studio. The path diagram can show or hide autoregressive paths, cross-lagged paths, concurrent covariances, covariates, standardized coefficients, p values and intervals. Hiding non-significant paths changes only the display; the paths stay in the model.

Reading a report requires the matching model.out in the project folder. Do not copy output between projects and ignore the source warning. If the origin of a result is unclear, keep the original files and run the analysis again.

## 5 RI-CLPM: random-intercept cross-lagged panel model

### 5.1 First trial run

1. Choose RI-CLPM on the home page; "Load simulated example" loads a four-wave RI example.
2. The example has three constructs, a time-invariant covariate Z and a preset three-wave indirect effect. With bootstrap mediation, ML is used.
3. Check that the covariate predicts only the random intercepts; after the run, look at the within-person paths, indirect effects and variance components.
4. The example values are for testing the workflow and are not research findings.

Data, variable mapping, measurement quality and mediation are set up as for CLPM; see 4.2, 4.3 and 4.5.

### 5.2 What RI and W mean in the diagram

The model splits each wave's score into the wave mean, a stable random-intercept component and a within-person deviation. RI is the stable between-person component; W is the within-person deviation from it. The diagram keeps the RI factors on the left.

Random-intercept variances and covariances describe stable between-person differences; within-person lagged paths describe how a deviation at one wave relates to the deviation at the next. Later within-person variances are innovation (residual) variances. Do not mix the two levels in one sentence of your conclusions.

### 5.3 Covariates and variances

Time-invariant covariates predict only the random intercepts; the scope is fixed to random_intercepts. They do not predict within-person fluctuations. With covariates, random-intercept variances are conditional residual variances.

This version decomposes composite scores, with observed residual variances fixed to 0, so measurement error is not estimated separately. Three waves is what the software needs to run; it does not mean the RI decomposition is stable in your sample. Negative variances, serious non-positive-definite results or missing required intervals stop automatic conclusions.

### 5.4 Results

In addition to the CLPM sections, Results Studio shows a variance table for the random intercepts and within-person components (RI variance components). Path-diagram options are the same as in 4.6.

### 5.5 Converting a CLPM to RI-CLPM

An existing CLPM mapping can be turned into a new RI configuration. You must estimate again; renaming old CLPM output does not make it an RI result.

## 6 LGCM: latent growth curve model

### 6.1 First trial run

1. Click "Load simulated example" on the data page. The example has 2000 people, 5 waves and 5 continuous simulated items per wave.
2. Check missingness, distributions and valid waves in "1 Data → Data quality checks", and α and cross-wave correlations in "3 Measurement quality".
3. On "Variable mapping", check the times 0, 0.5, 1, 1.5, 2, unit year, reference time 0.
4. On the model page choose all three candidates (intercept-only, linear, quadratic); on the run page click "New analysis: run all".
5. In Results Studio choose a candidate and look at Tables 1–4 and the curves. One inadmissible candidate does not mean all candidates failed.

### 6.2 Data quality: more than one total N

These checks run before Mplus estimation and do not require choosing a growth form first.

- Raw, included and excluded counts: does this match your predefined analysis sample?
- People with only one valid wave: included under the default rule, but they contribute little direct information about change.
- Valid N and missing rate per wave: the denominator is the included sample, not all original rows.
- Mean, SD, minimum and maximum: catch unit, scoring or missing-code errors early.
- Skewness and excess kurtosis: for checking distribution shape; no single cut-off decides whether the model applies.
- Distribution of the number of valid waves: tells mostly complete samples apart from samples where most people have few waves.

After you enter the theoretical minimum and maximum of the score on the measurement-quality page, the software shows how many cases fall outside that range and the proportions at the lowest and highest possible scores. Enter these values from the scale's scoring rules, not from the smallest and largest values that happen to appear in the data. Out-of-range cases are flagged, not deleted; check reverse-scored items, sum versus mean scoring, data entry and missing codes first.

Changing the file, mapping, waves, missing codes or range clears earlier quality results. Click "Check data" or "Refresh measurement quality" to recompute. When you open an existing project, you see the frozen sample of that project, not a file currently selected elsewhere.

### 6.3 Measurement quality: α and cross-wave correlations

With scores only, the page shows pairwise cross-wave Pearson correlations with their pairwise valid N; it does not compute an α that cannot exist. With items, click "Select items per wave" and choose at least 2 distinct continuous item columns per wave. Recode reverse-scored items first; ID and wave columns cannot be items.

α uses complete cases on all selected items at that wave within the included sample, and the table shows the actual N. The formula is k/(k−1) × [1 − sum of item variances / variance of the item total]. Too few complete cases, constant items or a total without variance are marked as not computable. A negative α means you should check item direction and scoring; it is not turned positive.

LGCM does not run an item CFA yet. Supplying items changes only the quality description; it does not make the items growth-model indicators. In the simulated example the mean of the 5 items equals the simulated composite score; this is a teaching construction, not a real questionnaire.

### 6.4 Real time and the reference point

For example, five waves six months apart: 0, 0.5, 1, 1.5, 2, unit year, reference 0. You can also use 0, 6, 12, 18, 24, unit month; coefficient units change accordingly. With unequal intervals, enter the real times instead of 0, 1, 2.

Time inside the model is "actual time − reference time". With the first wave as reference, I can be called the initial level; with a later reference, call it the level at the reference time. Everyone must share the same time schedule; this version does not handle individually varying times.

### 6.5 Three candidates

| Candidate | Mean curve | Meaning |
| --- | --- | --- |
| Intercept-only | μI | The average level is constant; individual levels may still differ |
| Linear | μI + tμS | A constant average rate of change |
| Quadratic | μI + tμS + t²μQ | The rate of change itself changes over time; at least 4 waves |

The software checks the rank of the loading/moment mapping, but you still need to look at the Mplus information matrix and the actual solution. Four waves do not guarantee that every constraint is identified.

### 6.6 Growth variances and residuals

"free" allows individual differences. Fixing a variance to a non-negative value needs a reason; fixing it to 0 also fixes that factor's covariances to 0. Do not keep trying constraints just to remove a negative variance.

Observed residuals "free_by_wave" are free at each wave; "equal_across_wave" are equal across waves. These change the model's assumptions, not just the figures. The variance settings apply to the corresponding growth factors in all selected candidates.

The minimum number of valid waves defaults to 1. A stricter rule changes the sample and should be stated in advance. All candidates use the same rule. Each candidate keeps its own syntax and output, so they never overwrite each other.

### 6.7 Reading the tables and curves

Look at candidate status and required diagnostics first, then fit and parameters. Do not choose a model by starting from the nicest-looking figure.

| Table/view | Purpose |
| --- | --- |
| Table 1 Sample | Inclusion and exclusion |
| Table 2 Descriptives | N, mean, SD, range and distribution at each wave |
| Table 3 Model comparison | Candidate status, fit, AIC/BIC and admissibility; a single-candidate HTML report shows that model's fit |
| Table 4 Growth parameters | Unstandardized means, variances, covariances, SEs and 95% intervals |
| Table 5 and quality supplements | Item α, cross-wave correlations, valid waves and distribution checks (when the data allow) |
| Observed and model-implied curves | Raw wave means compared with Mplus model-implied means |

"Report generated" does not mean "required checks passed". When a random slope or a quadratic term is added, the comparison involves whether a variance is 0, so the usual chi-square difference test does not apply and this version does not report that p value automatically. AIC/BIC do not pick a single correct model either.

The dashed line with open circles shows the actual mean of the non-missing scores at each wave in the analysis sample, labelled with the valid N. The solid line is computed from the unstandardized growth-factor means; it is not a polynomial fitted to the raw means. The two lines can differ because of who is missing or because of model constraints. This version does not extrapolate or draw confidence bands for the mean.

I is the reference level; in a quadratic model S is the rate of change at the reference time and Q is the curvature term. The instantaneous rate of change is S + 2Qt. A positive Q alone does not make a U shape; check whether the turning point lies within the observed period and how uncertain it is.

Figure titles and axis labels are display settings and do not change the statistical time unit. Changing actual times requires a new analysis; relabelling the axis from "years" to "months" does not re-estimate the model.

### 6.8 Candidate files, opening existing analyses and importing output

Each candidate is in the candidates subfolder of the batch. The batch comparison table summarizes candidates, but a single-candidate report covers only that candidate. Explain your reasons for the final model choice.

With "Open existing analysis…", choose the root folder that contains batch_manifest.json, not a candidate folder. After choosing a candidate on the results page, you can import a `.out` produced from that prepared project's syntax. It must contain a verifiable input echo, and the estimator and N must match. Existing output is never overwritten. Reading an arbitrary `.out` without a matching prepared project is not available yet.

Cancelling keeps completed candidates and marks the candidate being estimated as interrupted. If incomplete output is left, do not rerun over it; create a new batch.

### 6.9 Not supported yet

Conditional growth, parallel processes, multiple-group growth differences, individually varying times, item-level longitudinal CFA in LGCM, multiple-indicator latent growth, confidence bands for the mean, individual trajectory plots, growth path diagrams and DOCX export. The item α provided is a separate quality description and does not replace these features. This version of LGCM also has no formal multiple-group comparison, so do not assemble such a conclusion from other output.

## 7 DSEM: dynamic structural equation modelling

### 7.1 First trial run

1. Choose DSEM on the home page and click "Load simulated example".
2. Check ID, planned time, X and Y. Do not close up time numbers after missed occasions.
3. Set Mplus, then prepare first or run everything. Bayesian estimation can take longer than ordinary panel models.
4. Check the original Mplus output and chain diagnostics before interpreting the average lagged effects; seeing the results table does not mean convergence has been confirmed.

### 7.2 Data and planned time

This version fits a bivariate continuous VAR(1) model. The data are a CSV file in long format, and the time column is the planned occasion number starting from 1. If 40 days were planned and day 5 was missed, do not renumber day 6 as 5. The "2 Demographics" page describes each participant once; demographics are not added to the model automatically.

### 7.3 Model setup

The model has average autoregressive and cross-lagged slopes and lets these slopes vary across people. "Random-effect covariances" defaults to "Freely estimated (recommended)"; "Fixed at 0 (simplified model)" is also available. Residual variances are not random parameters. Additional time trends, multivariate mediation, moderation and classroom-level nesting are not implemented.

### 7.4 Bayesian estimation and diagnostics

Set the number of chains, the minimum iterations and the random seed explicitly. The minimum-iterations setting is neither the number actually completed nor proof of convergence. Check trace plots, PSR, stability with longer chains, prior sensitivity, time structure, stationarity and the missing-data mechanism yourself.

### 7.5 Interpreting results

The four paths in Table 3 are average random slopes, unstandardized, with 95% equal-tailed credible intervals. They are not each person's effect, and Bayesian credible intervals should not be called bootstrap confidence intervals. An interval that includes 0 does not prove the effect is 0.

## 8 MLM: diary multilevel regression and mediation

The full MLM guide is in docs/MLM_日记多层模型使用说明.html (in Chinese). This chapter gives the main points.

### 8.1 First trial run

1. On the home page open "MLM · Diary multilevel regression & mediation" and click "Load simulated example". The example is independently generated: 240 people × 14 days, X = CS, M = M, Y = PB, with Age and Gender01 as person-level variables.
2. Check the roles on the variable-mapping page; choose "Multilevel mediation (1-1-1, fixed slopes)" on the model page.
3. Check the analysis sample on the data-quality page; confirm the Mplus path on the run page and click "New analysis: run all".
4. In Results Studio, Table 4 shows paths such as a, b and c′; Table 5 shows within- and between-person indirect effects and total effects.

### 8.2 Data and variables

One row per person per measurement. At minimum you need ID, time, daily X and daily Y; mediation also needs daily M. Age, gender and similar variables can be person-level covariates; they must be numerically coded and constant within a person. ID plus time must be unique; do not renumber after missed occasions.

### 8.3 Three models

- Random-intercept regression: X is split into each person's mean and the deviation on each occasion, giving between- and within-person coefficients. Do not mix the two.
- Random-slope regression: the within-person X slope may differ across people; the slope variance and intercept–slope covariance are estimated.
- 1-1-1 fixed-slope mediation: within-person indirect effect aw×bw, between-person indirect effect ab×bb. The three variables are measured on the same occasion, so these are same-day indirect associations; the model itself does not establish order or causality.

### 8.4 Estimation and missing data

MLR is the default and ML is also available. Intervals are normal-approximation intervals, and the indirect-effect products use the delta method, not bootstrap. Missing data are handled by using the complete cases as a common sample, not FIML. All coefficients are unstandardized.

## 9 Is the output usable? Four levels of checks

### 9.1 Level 1: files and source

Confirm that the data, syntax, model, estimator and sample belong together. internal_bound means the output is tied to this run on this computer; it is not a statistical quality certificate. external_unverified means the output was imported and cannot independently prove that the data read at run time match the current data.

### 9.2 Level 2: is the estimation usable?

Look at normal termination, errors, negative variances, non-positive-definite matrices, SEs that could not be computed, bootstrap completion or Bayesian diagnostics. Automatic checks differ by module; not being flagged does not mean there is no problem. Keep the original `.out`; do not submit only a figure.

### 9.3 Level 3: were the values extracted correctly?

Spot-check that parameters, scales, SEs and intervals in the original output match the tables. Fixed parameters of 0 or 1 are not significance tests. Read p = .000 in Mplus as p < .001. When df = 0, overall fit cannot be used to judge the model.

### 9.4 Level 4: does the research interpretation hold?

Check measurement comparability, time coding, missing-data mechanism, model constraints, how much information the sample carries, and theory. Automatic reports are drafts and do not produce causal conclusions. Ticking manual review only records the researcher's confirmation; it is not independent evidence.

## 10 Result files and figures

### 10.1 What is in a run folder

Each run has a data snapshot, the frozen configuration, `model.inp`, `model.dat`, the Mplus output, a results JSON, tables and reports. The JSON is for traceability by the program, not a report for reading.

### 10.2 Figure formats and editing

PNG is for inserting into documents; SVG is easier to edit further. Do not edit numbers on a figure so that it disagrees with the results table. The user manual is provided as HTML and Markdown; print the HTML from a browser if needed. Display options for each module's figures are described in 4.6 and 6.7.

## 11 Saving, reopening and upgrading

### 11.1 Prepare, estimate, report

**Prepare** saves the snapshot and syntax; **estimate** runs Mplus; **report** reads existing output and generates materials; **run all** chains these stages. Create a new folder for a new analysis; use continue estimation for the same frozen specification.

### 11.2 After settings or the version change

When statistical settings or program code change, old runs are never reused silently. You can still open old HTML reports and tables; to re-estimate, create a new folder. Keep display settings and model settings apart: changing a title does not change the model. For opening and importing existing LGCM analyses, see 6.8.

## 12 Cancelling, troubleshooting and common messages

### 12.1 Common messages

| Symptom | Check first | What to do |
| --- | --- | --- |
| The old interface still appears | Has the window been restarted? | Finish the task, then close and restart; updated files do not replace an open window |
| Data quality is empty | Is the mapping complete? Were settings just changed? | Refresh the check and read the error message; no need to re-estimate |
| α says no items were provided | Are there only composite scores? | Select items, or report that it was not tested; do not use score correlations as α |
| Duplicate ID × wave | Are there duplicate records in long data? | Resolve duplicates according to your study rules; do not just keep the first row |
| A wave has no variance | Missing codes, wrong column, everyone identical | Check the data; do not add random noise to "fix" it |
| Mplus not found | Program path and licence | Choose the real program; preparation can be done first |
| Process exited with 0 but no usable results | Mplus errors, licence or model problems | Check model.out and the process log; exit code 0 does not guarantee success |
| Negative variance / not positive definite | Data, identification, constraints, parameter values | Stop positive conclusions; respecify on theoretical grounds and create a new run |
| Incomplete CI or mediation extraction | Output correspondence, estimation settings, completed draws | Keep the original output; do not fill in zeros or substitute other intervals (see 4.5) |
| A frozen run or its files were modified | Was a folder reused or a snapshot edited? | Create a new analysis; old results are kept and the hash check is not bypassed |
| The program version changed | Was an old project re-estimated after updating? | Read the old report or use the original version; create new analyses in the new version |
| A .run.lock file exists | Is a process still running? | Make sure the process has ended; do not delete the lock while a run is in progress |

### 12.2 Cancelling a run

For cancelling LGCM, see 6.8. In other modules, wait for the task to finish before going back. The Windows cancellation flow has not been tested on a Windows machine.

## 13 Export, privacy and sharing

The report ZIP collects tables, figures and texts from an allow-list and verifies their hashes. It does not package raw person-level data, ID mappings or the whole project folder. Export to a location outside the run folder.

CSV tables may still contain variable names and labels you set, so check them before sharing. A full run folder contains a raw data snapshot; do not share the whole runs folder as a public report package. Keep the SIMULATED label on simulated data so that teaching figures are not mistaken for empirical findings.

## 14 Writing methods and results

### 14.1 Methods

At minimum, report the inclusion rule, time and unit of each wave, variables and scoring, missing-data handling, model form, constraints, covariate roles, estimator and software version, plus bootstrap or Bayesian settings. Describe item-level measurement checks separately from the structural model.

### 14.2 Results

First report estimation and admissibility, then the relevant parameters and intervals. Keep CLPM and RI-CLPM levels distinct; for LGCM state the reference time and curvature; for DSEM state that slopes are unstandardized average slopes with credible intervals; for MLM separate within- and between-person coefficients.

### 14.3 Wording

"No statistical evidence was found" is not "there is no effect". "Significant in one group but not the other" is not a significant group difference.

Do not use a draft that still contains "to be checked" markers as your final paper. Fill in the actual study information and make sure the numbers agree across tables, figures and text.

## 15 Command line and reproducible materials

Run these commands in the software folder, with the Python dependencies installed:

```sh
python3 pipeline.py models
python3 pipeline.py prepare --config examples/lgcm/config.json
python3 pipeline.py estimate --config examples/lgcm/config.json
python3 pipeline.py report --config examples/lgcm/config.json
```

`all` runs prepare, estimate and report together. Before running again, change output_dir to a new folder; do not delete old results to make a run look like the first one. Other modules use the configuration in their examples subfolders. Change the data and Mplus paths for your computer.

For reproducibility, keep the software version, frozen configuration, a secure archive of the raw data, syntax, full output, diagnostic notes and generated reports. For public sharing, make a separate report package without private person-level data.

## 16 Testing in this version and limitations

This release records automatic tests, real Mplus runs, agreement between parameters and figures, interface structure checks and visual checks separately. Automatic tests and substitute-widget tests do not prove the real window works, and a generated report file does not prove its browser layout has been checked.

For 0.5.0, the interface was checked on a Linux virtual display: Chinese and English screenshots were taken of the home page, the getting-started guide and the main pages of each module, to confirm that text is complete and buttons are not covered. The Windows installer is built by GitHub Actions after all automatic tests pass. Window appearance on real macOS and Windows machines (fonts, scaling, high-resolution screens) has not been checked one by one; please report any layout problems. Scientific PNG figures can be checked on their own, and numerical results can be verified item by item against the real output.

## 17 Method references and further reading

These sources were used to check the model syntax and methods. What LongPsych supports is defined by this manual and the actual implementation, not by everything Mplus can do.

- [Mplus User's Guide, Chapter 6: Growth modeling](https://www.statmodel.com/HTML_UG/chapter6V8.htm)
- [RI-CLPM and extensions: Mplus syntax](https://jeroendmulder.github.io/RI-CLPM/mplus.html)
- [Mplus User's Guide, Chapter 9: Multilevel modeling](https://www.statmodel.com/HTML_UG/chapter9V8.htm)
- [Mplus: chi-square difference testing with robust estimators](https://www.statmodel.com/chidiff.shtml)
- [Preacher, Zyphur & Zhang: A general multilevel SEM framework for assessing multilevel mediation](https://www.statmodel.com/download/pzz_012610_for_web.pdf)

Growth-model articles supplied by the user were used as references for how to organize reports and specify models. The software does not copy estimates from articles, and it does not treat internally inconsistent numbers in an article as test values.
