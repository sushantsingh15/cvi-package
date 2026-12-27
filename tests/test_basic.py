from importlib.metadata import version

import numpy as np
import pandas as pd
import pytest

import composite_vulnerability
from composite_vulnerability import (
    CompositeVulnerabilityIndex,
    CVIValidationError,
    load_bihar_example,
    vulnerability_score,
)

# Classes from section 3.5 of Singh and Vedwan (2015).
PUBLISHED = {
    "Katihar": 5, "Vaishali": 4, "Samastipur": 4, "Khagaria": 4, "Purnia": 4,
    "Buxar": 3, "Patna": 3, "Begusarai": 3, "Bhagalpur": 3, "Saran": 3,
    "Darbhanga": 3, "Kishanganj": 3, "Bhojpur": 2, "Lakhisarai": 2, "Munger": 1,
}
# Geology classes from section 3.3.3 and figure 9.
GEOLOGY = {
    "Darbhanga": 5, "Katihar": 5, "Khagaria": 5, "Kishanganj": 5, "Purnia": 5,
    "Buxar": 4, "Bhojpur": 4, "Saran": 4, "Vaishali": 4, "Samastipur": 4,
    "Begusarai": 4, "Patna": 3, "Bhagalpur": 3, "Lakhisarai": 2, "Munger": 1,
}


def score(values, label="Exposure", **options):
    data = pd.DataFrame({"id": range(len(values)), "x": values})
    category = pd.DataFrame({"Variable": ["x"], "Vulnerability": [label]})
    return vulnerability_score(data, category, **options)


def x(result):
    return result.scored_data["x"].tolist()


def test_version_is_the_same_everywhere():
    assert composite_vulnerability.__version__ == version("cvi-package")


def test_equal_intervals_worked_by_hand():
    # Range 0 to 10, step 2, limits 2, 4, 6, 8, 10. A value on a limit goes down.
    result = score([0, 2, 2.1, 4, 5, 8, 10])
    assert x(result) == [1, 1, 2, 2, 3, 4, 5]
    assert result.variable_intervals.loc[0, ["VI1", "VI5"]].tolist() == [2, 10]


def test_mean_and_final_class_worked_by_hand():
    data = pd.DataFrame({"id": list("abc"), "e": [0, 5, 10], "flood": ["No", "Yes", "Yes"], "lit": [100, 50, 0]})
    category = pd.DataFrame(
        {"Variable": ["e", "flood", "lit"], "Vulnerability": ["Exposure", "Exposure", "Adaptive Capacity"]}
    )
    out = vulnerability_score(data, category).scored_data
    # a: (1+0+1)/3, b: (3+1+3)/3, c: (5+1+5)/3
    assert out["CVI"].tolist() == pytest.approx([2 / 3, 7 / 3, 11 / 3])
    assert out["final_class"].tolist() == [1, 3, 5]


def test_bihar_classes_against_the_paper():
    out = vulnerability_score(**load_bihar_example()).scored_data.set_index("Districts")
    gap = out["final_class"].astype(int) - pd.Series(PUBLISHED)
    assert (gap.abs() <= 1).all()
    assert (gap == 0).sum() == 10
    assert out["CVI"].idxmax() == "Katihar"
    assert out["CVI"].idxmin() == "Munger"


def test_bihar_geology_matches_the_paper_exactly():
    example = load_bihar_example()
    names = ["Geological formation", "Lithology", "Physiography"]
    example["data"] = example["data"][["Districts"] + names]
    example["category"] = example["category"][example["category"]["Variable"].isin(names)]
    example["prescored"] = None
    out = vulnerability_score(**example).scored_data.set_index("Districts")
    assert out["final_class"].to_dict() == GEOLOGY


def test_small_and_close_values_are_kept_apart():
    assert x(score([0.01, 0.02, 0.03, 0.04]))[0] < x(score([0.01, 0.02, 0.03, 0.04]))[-1]
    assert x(score([1000, 1010, 1020, 1040])) == [1, 2, 3, 5]


def test_numbers_stored_as_text():
    assert x(score(["9", "10", "100"])) == [1, 1, 5]


def test_negative_values():
    assert x(score([-10, 0, 10])) == [1, 3, 5]


def test_codes_set_the_order():
    codes = {"x": {"Low": 1, "Medium": 3, "High": 5}}
    assert x(score(["Low", "medium ", "HIGH"], codes=codes)) == [1, 3, 5]
    assert x(score(["Low", "Medium", "High"], "Adaptive Capacity", codes=codes)) == [5, 3, 1]


def test_yes_no_and_bool():
    assert x(score(["Yes", "no", " YES"])) == [1, 0, 1]
    assert x(score([True, False])) == [1, 0]
    assert x(score(["Yes", "No"], "Adaptive Capacity")) == [0, 1]


def test_prescored():
    assert x(score([1, 3, 2], prescored=["x"])) == [1, 3, 2]
    with pytest.raises(CVIValidationError, match="from 0 to 5"):
        score([1, 9], prescored=["x"])


@pytest.mark.parametrize("label", ["Adaptive Capacity", "adaptive_capacity", " Adaptive-capacity "])
def test_adaptive_capacity_is_reversed(label):
    assert x(score([0, 5, 10], label)) == [5, 3, 1]


def test_log_transform():
    assert x(score([0, 9, 99], log_transform=True)) == [1, 3, 5]
    with pytest.raises(CVIValidationError, match="log_transform"):
        score([-1, 5], log_transform=True)


def test_missing_values():
    with pytest.warns(UserWarning, match="Missing values"):
        out = score([1, None, 5]).scored_data
    assert out.loc[1, "final_label"] is None
    assert np.isnan(out.loc[1, "CVI"]) and pd.isna(out.loc[1, "final_class"])
    assert out["final_class"].tolist()[::2] == [1, 5]


@pytest.mark.filterwarnings("ignore::UserWarning")
def test_constant_and_single_row():
    assert score([3, 3]).scored_data["final_class"].tolist() == [1, 1]
    assert score([3]).scored_data["final_class"].tolist() == [1]


@pytest.mark.parametrize(
    "values, message",
    [
        (["Low", "Medium", "High"], "not a number"),
        (["900", "1,200"], "not a number"),
        (["5", "n/a"], "not a number"),
        ([1.0, np.inf], "infinite"),
        ([None, None], "no values"),
    ],
)
def test_bad_values_stop_the_run(values, message):
    with pytest.raises(CVIValidationError, match=message):
        score(values)


@pytest.mark.parametrize("label", ["Adaptive Capcity", None])
def test_unknown_label(label):
    with pytest.raises(CVIValidationError, match="not known"):
        score([1, 2], label)


@pytest.mark.parametrize("value", [1, 0, 2, 4, 6, 3.0, "5", True, None])
def test_bad_index_value(value):
    with pytest.raises(CVIValidationError, match="3 or 5"):
        score([1, 2], index_value=value)


def test_three_levels_worked_by_hand():
    # Range 0 to 9, step 3, limits 3, 6, 9.
    result = score([0, 3, 4, 6, 9], index_value=3)
    assert x(result) == [1, 1, 2, 2, 3]
    assert result.average_thresholds["class"].tolist() == [1, 2, 3]
    assert x(score([0, 4, 9], "Adaptive Capacity", index_value=3)) == [3, 2, 1]


def test_class_names():
    three = score([0, 5, 10], index_value=3)
    assert three.scored_data["final_label"].tolist() == ["Resilient", "At risk", "Vulnerable"]
    assert three.average_thresholds["label"].tolist() == ["Resilient", "At risk", "Vulnerable"]
    # Table 2 of Singh and Vedwan (2015).
    assert score([0, 3, 5, 7, 10]).scored_data["final_label"].tolist() == [
        "Resilient", "At risk", "Less vulnerable", "Moderately vulnerable", "Highly vulnerable",
    ]


def test_an_indicator_may_use_only_some_levels():
    codes = {"x": {"a": 1, "b": 2, "c": 4}}
    assert x(score(["a", "b", "c"], codes=codes)) == [1, 2, 4]


def test_default_is_five_levels():
    assert score([1, 2]).metadata["index_value"] == 5
    assert score([1, 2], index_value=np.int64(3)).metadata["index_value"] == 3


def test_scores_must_fit_the_chosen_level():
    codes = {"x": {"a": 1, "b": 4}}
    assert x(score(["a", "b"], codes=codes)) == [1, 4]
    with pytest.raises(CVIValidationError, match="from 0 to 3"):
        score(["a", "b"], codes=codes, index_value=3)
    with pytest.raises(CVIValidationError, match="from 0 to 3"):
        score([1, 4], prescored=["x"], index_value=3)


def test_bihar_with_three_levels():
    result = vulnerability_score(**load_bihar_example(index_value=3))
    out = result.scored_data.set_index("Districts")
    assert set(out["final_class"]) == {1, 2, 3}
    assert out.drop(columns=["CVI", "final_class", "final_label"]).max().max() == 3
    assert out.loc["Katihar", "final_class"] == 3
    assert out.loc["Munger", "final_class"] == 1


@pytest.mark.parametrize(
    "options",
    [
        {"codes": {"y": {"a": 1}}},
        {"codes": {"x": {"a": 9}}},
        {"codes": {"x": {"a": 1}}},
        {"codes": {"x": {"a": 1, "A": 2}}},
        {"prescored": ["y"]},
        {"prescored": "x"},
    ],
)
def test_bad_options(options):
    with pytest.raises(CVIValidationError):
        score(["a", "b"], **options)


def test_bad_tables():
    category = pd.DataFrame({"Variable": ["x"], "Vulnerability": ["Exposure"]})
    for data in (
        [1],
        pd.DataFrame(),
        pd.DataFrame({"id": [1]}),
        pd.DataFrame({"id": [1], "CVI": [1]}),
        pd.DataFrame({"id": [1], "z": [1]}),
        pd.DataFrame([[1, 2, 3]], columns=["id", "x", "x"]),
    ):
        with pytest.raises(CVIValidationError):
            vulnerability_score(data, category)


def test_inputs_are_not_changed_and_class_matches_function():
    example = load_bihar_example()
    before = example["data"].copy(), example["category"].copy()
    first = vulnerability_score(**example)
    model = CompositeVulnerabilityIndex(codes=example["codes"], prescored=example["prescored"])
    second = model.fit_transform(example["data"], example["category"])
    pd.testing.assert_frame_equal(first.scored_data, second.scored_data)
    pd.testing.assert_frame_equal(before[0], example["data"])
    pd.testing.assert_frame_equal(before[1], example["category"])


def test_row_index_does_not_matter():
    example = load_bihar_example()
    plain = vulnerability_score(**example).scored_data["CVI"].tolist()
    example["data"].index = [7] * len(example["data"])
    assert vulnerability_score(**example).scored_data["CVI"].tolist() == plain
