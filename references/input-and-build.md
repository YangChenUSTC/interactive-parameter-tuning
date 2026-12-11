# Input and build

The builder uses only the Python standard library. It creates a self-contained English HTML page with no network dependencies. Run from the skill directory or pass absolute paths. On Windows, use `py -X utf8`.

```console
python scripts/build_viewer.py runs.csv --axes learning_rate batch_size weight_decay --metric accuracy --objective max --scale learning_rate=log --output tuning.html

python scripts/build_viewer.py runs.tsv --axes learning_rate batch_size weight_decay warmup_ratio --metric validation_loss --objective min --scale learning_rate=log --status-column status --success complete --output tuning.html

python scripts/build_viewer.py --demo 4 --output tuning-demo.html
```

- Use either CSV or TSV with a header and one row per trial or replicate. UTF-8 with a BOM is supported. Select three or four columns with `--axes`. The four-parameter viewer initially slices the last axis.
- Numeric axes are ordered by numeric value. Text axes retain the order in which levels appear. Override the inferred scale with repeatable `--scale COLUMN=linear`, `COLUMN=log`, or `COLUMN=categorical`. The log transform requires positive numeric values.
- Extra input columns are ignored. To condition on additional parameters, first filter the source rows to the requested settings. To compare different datasets, seeds, or run protocols, choose consistently scoped input before building.
- With `--status-column STATUS`, only the requested status values are included. The default is `complete`; pass `--success` repeatedly to allow other spellings or multiple statuses. Matching ignores case. Without a status column, each row needs a finite metric and nonempty axis values.
- Repeated parameter tuples are reduced to their arithmetic mean, with the replicate count kept for display. The script prints an audit summary with included and excluded rows, unique configurations, and replicates. A missing tuple has no plotted point or assigned score. Ranks are global within the input. A cutoff through tied scores can retain only some of those configurations.
- Review the generated page. For three parameters, check filtering, rotation, and point details. For four parameters, add, move, and delete a slice, and compare the same point across slices. Share the local page or open it in the user's chosen viewer. The page embeds the supplied data.
- For an in-chat preview, pass `--fragment` and place the result in the current chat's inline visualization directory. This output uses the host's styles and must be under 1 MB. Use standalone HTML for larger data.
