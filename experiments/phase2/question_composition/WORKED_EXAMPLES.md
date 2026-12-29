# Worked questions for review

These are exploratory reconstructions written after inspecting the run. They illustrate what a reviewer could assess. They do not establish novelty or performance.

## Forecasting congestion cost after a change in traffic patterns

**Sources.** One economics abstract compares survey forecasts with an autoregressive baseline and discusses changes in the underlying process. One transport abstract decomposes congestion cost into travel time, energy and fuel-related costs. [Inflation forecasting](https://openalex.org/W2244756639) · [Beijing congestion cost](https://openalex.org/W2361138659)

**Question.** After a traffic regime change, does switching between an autoregressive forecast and a richer traffic model based on their recent errors improve out-of-sample forecasts of travel-time and fuel cost relative to either model alone?

**Test.** Replay chronologically with three arms, identical observations and a fixed horizon. Choose the switch using past errors only. Predefine regime blocks and report component-level absolute error, especially in the first week after a shift. Fuel and energy accounting requires a consistent estimand to avoid double-counting.

**Prior-art check.** The wider search surfaced traffic regime modeling [1] and traffic prediction across changed demand periods [2]. That puts regime-sensitive prediction in established territory. Exact prior work on the switching rule and cost components remains unverified. [1] https://consensus.app/papers/details/w:0c46eaab-5acc-467f-81c4-45b44c4d4ee5/?utm_source=chatgpt · [2] https://consensus.app/papers/details/w:1dac8dc2-8483-48df-83ba-31c31f4330ee/?utm_source=chatgpt

## Does accessibility improve forecasts of office growth?

**Sources.** One transit study separates service coverage and temporal frequency and uses a structural equation model. One office demographic model uses a logistic-growth approximation and interactions between firm size and location attributes. [Transit service study](https://openalex.org/W7233637823) · [Office growth model](https://openalex.org/W657104885)

**Question.** Does adding temporal transit frequency alongside spatial coverage improve out-of-area calibration of predicted office-firm growth relative to a location-only office demographic model?

**Test.** Compare a location-only model, coverage alone, and coverage plus frequency with geographically held-out regions and chronological validation. Report forecast error and calibration by firm-size band. Selection of transit service is endogenous, so the initial claim concerns prediction. Effects of changing service require a separate design.

## A source pair that still lacks a usable transfer

The role ranker connected dynamic bus dispatch to an Australian Medicare expenditure model. The visible passages both mention modeling and data. The dispatch optimization has a sequential control decision, while the target excerpt describes an estimation problem. A reviewer would need to identify a common decision, resource constraint and observable outcome to form a concrete transfer. Retain the proposal with those slots blank for further exploration. [Bus dispatch](https://openalex.org/W2347769092) · [Expenditure model](https://openalex.org/W2001571037)
