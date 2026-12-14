# Pandas under interview conditions

## Run

From this directory, install dependencies with `python -m pip install -r requirements.txt`, then run `python analysis.py`. The script downloads the UCI Adult Census Income dataset (32,561 rows) and recognizes its `?` missing-value markers. An internet connection is needed on the first run.

## Part A - first contact

`analysis.py` prints the results of `shape`, `info()`, `describe()`, `isnull().sum()`, and `value_counts()` on `workclass`. Each inspection is followed by two sentences interpreting what it reveals. The original columns are inspected before whitespace normalization and feature engineering.

## Part B - vectorized work and merge

The script derives net capital with arithmetic, age bands with `np.where`, and education-level mean age with `groupby().transform()`. It uses one named-aggregation `agg()` call for the summary, then demonstrates a many-to-one education lookup merge and prints the row counts on both sides.

## Part C - view/copy warning

The filtered assignment can raise `SettingWithCopyWarning`: boolean indexing can return a view or a copy, making it unclear whether assignment targets the original DataFrame. Pandas versions using Copy-on-Write may report `ChainedAssignmentError` instead or handle this exact assignment without the traditional warning.

Two safe forms:

```python
subset = df.loc[df["age"] > 30].copy()
subset["senior"] = True
```

```python
df.loc[df["age"] > 30, "senior"] = True
```

The first makes and edits an independent subset. The second explicitly assigns into the original DataFrame.

## Part D - speed

The script times `apply(axis=1)` and vectorized multiplication on the full dataset, checks that their results match, and reports the median timing ratio. Timings vary with hardware and pandas version.

## Written answer - `loc` and `iloc` (150 words)

`loc` selects by labels; `iloc` selects by integer position. With `loc`, row and column endpoints in slices are included, and a label must exist. With `iloc`, slices follow Python's zero-based, end-exclusive convention, regardless of index labels. After filtering, the index may contain labels `[2, 7, 9]`, not consecutive positions. `df.loc[7, "age"]` retrieves the row whose index label is 7, while `df.iloc[1, 0]` retrieves the second row and first column by position. The distinction matters after sorting or filtering: assuming a row's position is its label can select a different person, or raise a KeyError when that label is absent. I use `loc` for conditions, index keys, and column names; I use `iloc` when an operation is intentionally positional, such as selecting the first ten rows or a column range. Explicitly choosing the indexer makes code reliable when row order changes and documents whether the selection depends on identity or position.
