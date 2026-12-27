# cvi-package

[![tests](https://github.com/sushantsingh15/cvi-package/actions/workflows/tests.yml/badge.svg)](https://github.com/sushantsingh15/cvi-package/actions/workflows/tests.yml)
[![PyPI](https://img.shields.io/pypi/v/cvi-package)](https://pypi.org/project/cvi-package/)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25678112.svg)](https://doi.org/10.5281/zenodo.25678112)

Composite Vulnerability Index (CVI) scoring in Python.

The package turns a table of indicators into one vulnerability score and one class for each place, household or other unit. It follows the method in:

> Singh, S. K. and Vedwan, N. (2015). Mapping composite vulnerability to groundwater arsenic contamination: an analytical framework and a case study in India. *Natural Hazards*, 75(2), 1883-1908. https://doi.org/10.1007/s11069-014-1402-2

## Install

```bash
pip install cvi-package
```

The import name is `composite_vulnerability`.

## Quick start

```python
from composite_vulnerability import load_bihar_example, vulnerability_score

result = vulnerability_score(**load_bihar_example())
print(result.scored_data[["Districts", "CVI", "final_class", "final_label"]])
```

## Choose 3 or 5 vulnerability levels

Set `index_value` to 3 or 5. The default is 5, as in the paper. Any other value raises `CVIValidationError`.

```python
result_5 = vulnerability_score(**load_bihar_example(index_value=5))
result_3 = vulnerability_score(**load_bihar_example(index_value=3))
```

With your own data, pass it straight to the function: `vulnerability_score(data, category, index_value=3)`.

Scores in `codes` and `prescored` must fit the level you choose: 0 to 3, or 0 to 5. In the Bihar example, the paper gives four lithology scores. With 3 levels, the two middle ones share the score 2.

## Use your own data

```python
import pandas as pd
from composite_vulnerability import vulnerability_score

data = pd.DataFrame({
    "Village": ["A", "B", "C"],
    "Poverty": [20.5, 35.0, 48.2],
    "Flood": ["No", "Yes", "Yes"],
    "Land": ["Hill", "Hill", "Plain"],
    "Literacy": [71, 55, 40],
})
category = pd.DataFrame({
    "Variable": ["Poverty", "Flood", "Land", "Literacy"],
    "Vulnerability": ["Sensitivity", "Exposure", "Sensitivity", "Adaptive Capacity"],
})

result = vulnerability_score(data, category, codes={"Land": {"Hill": 1, "Plain": 2}})
print(result.scored_data)
```

- `data`: the first column is the ID. Every other column is an indicator.
- `category`: the `Vulnerability` label must be `Exposure`, `Sensitivity` or `Adaptive Capacity`.

## How scoring works

| Indicator | Score |
|---|---|
| Numbers | The range is split into equal steps and scored 1 to 3, or 1 to 5 |
| Yes/No or True/False | Yes is 1, No is 0 |
| Text, such as soil type | The scores you give in `codes` |
| Already scored numbers | Used as they are, if named in `prescored` |

Adaptive Capacity scores are then reversed, so a high score always means more vulnerable. The CVI is the plain mean of all scores in the row, with equal weights. The CVI range is split into equal steps to give the final class:

| Class | Name with 3 levels | Name with 5 levels |
|---|---|---|
| 1 | Resilient | Resilient |
| 2 | At risk | At risk |
| 3 | Vulnerable | Less vulnerable |
| 4 | | Moderately vulnerable |
| 5 | | Highly vulnerable |

The names are in the `final_label` column. The 5 level names are from table 2 of the paper. The paper does not use 3 levels, so those names are a shorter version. The same name covers a wider range with 3 levels, so always say how many levels you used.

An indicator does not have to use every level. In the paper, for example, land type (physiography) has only the scores 1 and 2.

Option: `log_transform=True` takes `log(1 + x)` of the number indicators first. The paper does not mention this step, so it is off by default.

## What you get back

`vulnerability_score` returns a `CVIResult` with `scored_data`, `transformed_data`, `variable_intervals`, `adaptive_capacity_variables`, `average_thresholds`, `metadata` and `validation`.

## Please note

- **Classes are relative.** They compare rows within one table. Class 5 in one study is not the same as class 5 in another.
- **Missing values** are left out of the row mean, and you get a warning.
- **Unclear input stops the run.** Text without `codes`, unknown labels and infinite values raise `CVIValidationError`.
- **Match with the paper.** With the example data and 5 levels, 10 of 15 districts get the same final class as in the paper. The other 5 (Buxar, Darbhanga, Kishanganj, Purnia and Vaishali) differ by one class. The geology classes match for all 15. The example stores arsenic as scores from 1 to 3, while the paper describes five levels.

## Help and contributions

Found a problem or have an idea? Please [open an issue](https://github.com/sushantsingh15/cvi-package/issues). To change the code, see the [guide for contributors](https://github.com/sushantsingh15/cvi-package/blob/main/CONTRIBUTING.md).

## License and citation

MIT. If you use this package in your work, please cite the paper above and the software:

> Singh, S. K. (2026). cvi-package: Composite Vulnerability Index (CVI) scoring in Python. Zenodo. https://doi.org/10.5281/zenodo.25678112

This DOI always points to the latest version. The same details are in [CITATION.cff](https://github.com/sushantsingh15/cvi-package/blob/main/CITATION.cff).
