# RAG Release Check

![Catch a citation regression hidden by the average. CANDIDATE   2 of 3 pass](assets/preview.png)

Compare two saved RAG runs case by case. The supplied candidate fixes a shipping lookup and introduces a stale refund citation. Both runs pass two of three cases. The command still flags the refund regression and returns exit code 1.

## Reproduce the decision

```bash
python check.py examples/labels.jsonl examples/baseline.jsonl examples/candidate.jsonl --k 3
```

For a passing control, use `examples/baseline.jsonl` for both run arguments.

| Input | One JSON object per line |
| --- | --- |
| Labels | Unique case ID, slice name and expected source IDs. An empty expected set means the system should abstain. |
| Saved run | Same case ID, ranked retrieved IDs, cited IDs and a Boolean abstention flag. |

[The evaluator](check.py) reports recall at K, before/after pass counts per slice, and case-level failure reasons. An answerable case passes when all expected evidence is retrieved within K, at least one relevant retrieved source is cited, and the system answers. An unanswerable case passes when the system abstains with no citations. These checks assess evidence IDs and abstention. Answer meaning and claim-level entailment require separate evaluation.

Exit codes are 0 for no new regressions, 1 for a paired regression and 2 for invalid inputs. [The examples](examples/) use three synthetic cases to illustrate the decision rule.

## Run the tests

Use Python 3.12 from this directory.

```bash
python -m unittest discover -v
```
