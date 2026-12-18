# Data sources

## `blood_group_distribution.csv`

ABO/Rh blood group counts of **123,900 healthy blood donors** who applied to the blood centre of
Marmara University Pendik Training and Research Hospital (Istanbul, Türkiye) between 2012 and 2018.

- Eren, C. (2019). *İstanbul İlinde ABO ve Rh Kan Grupları Dağılımının Analizi* (Analysis of the
  distribution of ABO and Rh blood groups in Istanbul). Dicle Tıp Dergisi / Dicle Medical Journal,
  46(2), 241–246.
- Full text (DergiPark): https://dergipark.org.tr/en/download/issue-file/18760
- Repository record: https://openaccess.marmara.edu.tr/entities/publication/a64c3d15-9720-4572-a138-7e053e4bffb9

The counts were typed in by hand from Table I of the article. The percentages are the
article's own rounded values; the simulation recomputes the proportions from the counts.

The same distribution is used for **donations (supply)** and for **transfusion requests (demand)**,
because the donor population of a city is used as an estimate of its patient population.

## `hospital_scenarios.csv`

Mean daily red blood cell (RBC) demand used for the three hospital-size scenarios
(small / medium / large). These values are **modelling assumptions** chosen by the group to
cover a range of blood bank sizes; they are not taken from a specific hospital's records.

## Other parameters (in `src/compatibility.py`)

| Parameter | Value | Source |
|---|---|---|
| RBC shelf life | 42 days (sensitivity: 21, 35, 42) | Red cells in SAGM additive solution are stored at 1–6 °C for up to 42 days; some countries apply 35 days (Canadian Blood Services, circular of information IM-00005; UK Standing Advisory Committee on Blood Components, *Shelf life of red cells in additive solution (SAG-M)*, 2005) |
| ABO/Rh compatibility | 8 × 8 table | American Red Cross, *Facts about blood and blood types* (redcrossblood.org) |
| Supply / demand ratio | 1.05 (sensitivity: 0.95–1.20) | Modelling assumption |
| Initial stock | 7 days of expected demand | Modelling assumption |
| Warm-up period | 60 days (not counted in the results) | Modelling assumption |
