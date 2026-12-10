# Research Evidence Register

This document records research leads and explains how evidence should be used.

Industry statistics are context. They are not measurements from the M5 dataset and must not be presented as predicted savings or project baselines.

## Evidence rules

For every statistic, record:

- Exact claim.
- Value or range.
- Year.
- Geography and industry.
- Sample or study scope.
- Source and direct link.
- Limitation.

Before using a source in a formal report, verify its full bibliographic details and the context of the number.

## Initial research leads

| Topic | Source | Use in this project |
|---|---|---|
| Inventory distortion, out-of-stocks, and overstocks | [IHL Group and Blue Yonder report](https://blueyonder.com/resources/retail-inventory-distortion-report) | Business context only |
| M5 dataset and competition background | [Makridakis et al.](https://doi.org/10.1016/j.ijforecast.2022.04.005) | Dataset and forecasting context |
| Forecast error and inventory cost | [Theodorou, Spiliotis, and Assimakopoulos](https://doi.org/10.1016/j.ejor.2024.12.033) | Supports policy-aware interpretation |
| Predictive uncertainty | [M5 uncertainty competition paper](https://doi.org/10.1016/j.ijforecast.2021.10.009) | Motivation for quantiles and intervals |
| M5 accuracy results | [M5 accuracy competition paper](https://doi.org/10.1016/j.ijforecast.2021.11.013) | Evaluation context |
| M5 practical conclusions | [M5 competition conclusions](https://doi.org/10.1016/j.ijforecast.2022.03.001) | Interpretation context |
| Retail forecasting research | [Retail forecasting review](https://ideas.repec.org/r/eee/intfor/v38y2022i4p1283-1318.html) | Broader field context |

## Responsible use

Do not turn a broad industry estimate into a claim about this project. Do not report stockout cost, overstock cost, inventory turnover, service level, or forecast accuracy benchmarks without stating the metric definition, period, scope, and source.


## Verified source entry — IHL inventory distortion 2023

- Report: Retail Inventory Distortion: The Good, the Bad, and the Ugly.
- Research organization: IHL Group.
- Hosting website: Blue Yonder.
- Scope: Worldwide retail; 2023 projections.
- Total inventory distortion: US$1.77 trillion.
- Out-of-stocks: Approximately US$1.2 trillion.
- Overstocks: US$562 billion.
- Source: https://blueyonder.com/resources/retail-inventory-distortion-report
- Location: Linked report introduction, printed page 2.
- Accessed: 2026-11-12.
- Verification: Landing page and report introduction checked.
  Full methodology and sample size not yet verified.
- Limitation: Industry estimates, not M5 results or guaranteed
  savings. Do not treat all costs as caused by forecasting errors.
- Project use: Historical context for the business problem.


## Verified source entry — M5 competition overview

- Title: Introduction to the M5 forecasting competition Special Issue.
- Authors: Spyros Makridakis, Fotios Petropoulos, Evangelos Spiliotis.
- Year: 2022.
- Journal: International Journal of Forecasting, 38(4), 1279–1282.
- Article type: Editorial overview.
- DOI: https://doi.org/10.1016/j.ijforecast.2022.04.005
- Accessible text: https://pmc.ncbi.nlm.nih.gov/articles/PMC9232271/
- Accessed: 2026-11-12.

### Findings relevant to this project

M5 involves daily retail sales, intermittent demand, and hierarchical
series whose lowest level is an individual product at a store.
It also provides explanatory information such as prices and events.

The article explains the value of comparing forecasting methods
under common data, metrics, and evaluation conditions.

### Verification and limitations

Bibliographic details and relevant discussion in Sections 1 and 2
were checked against the accessible article.

This overview does not establish a universal forecast-accuracy target.
Results from one competition may not generalize to other datasets.

### Project use

Supports the dataset choice, item-store forecasting level, attention
to zero-sales patterns, and consistent model-comparison rules.


## Verified source entry — U.S. retail inventory-to-sales context

- Report / Dataset: Monthly Retail Trade Survey (MRTS) — Inventories-to-Sales Ratios.
- Organization: U.S. Census Bureau (mirrored on FRED, Federal Reserve Bank of St. Louis).
- Scope: U.S. retail trade macro benchmarks (total retail `MRTSIR44000USS`, food & beverage `MRTSIR445USS`, general merchandise `MRTSIR452USS`).
- Metric meaning: Measures how many months of inventory retailers hold relative to monthly sales (the inverse of monthly inventory turnover). Lower ratios mean faster stock movement, and grocery/food stores hold less inventory relative to sales than general merchandise or apparel.
- Source: https://www.census.gov/retail/mrts/about_the_surveys.html
- Accessed: 2026-12-10.
- Verification: Official Census MRTS survey documentation and FRED series identifiers checked.
- Limitation: Macro U.S. industry ratios do not translate directly into item-store inventory targets or M5 stockout/overstock numbers.
- Project use: Business context for why inventory speed differs across retail categories.


## Verified source entry — M5 forecast accuracy and model comparison

- Title: M5 accuracy competition: Results, findings and conclusions.
- Authors: Spyros Makridakis, Evangelos Spiliotis, Vassilios Assimakopoulos.
- Year: 2022.
- Journal: International Journal of Forecasting, 38(4), 1346–1364.
- DOI: https://doi.org/10.1016/j.ijforecast.2021.11.013
- Accessed: 2026-12-10.

### Findings relevant to this project

Across 42,840 hierarchical Walmart retail time series evaluated with WRMSSE, global machine-learning models (especially LightGBM) and ensembles consistently outperformed traditional univariate statistical baselines by learning shared patterns across products, stores, prices, and calendar events.

### Verification and limitations

Bibliographic details and competition findings checked against published summaries of the paper.

WRMSSE is competition-specific and weights series across hierarchy levels; it does not define a universal WAPE or MAE percentage target for every retail dataset.

### Project use

Supports our plan to benchmark simple baselines first, then test global ML models (such as LightGBM) with price and calendar features.