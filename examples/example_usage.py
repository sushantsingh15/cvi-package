"""Score the Bihar example that comes with the package."""

from composite_vulnerability import load_bihar_example, vulnerability_score

result = vulnerability_score(**load_bihar_example())

table = result.scored_data[["Districts", "CVI", "final_class", "final_label"]]
print(table.sort_values("CVI", ascending=False).round(2).to_string(index=False))
