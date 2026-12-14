# Contributing to Atlas Genesis

Thank you for your interest. Atlas Genesis is a research programme: careful
measurements, reproductions and well-argued negative results are as valuable as
new code.

- **Code:** read the [development guide](docs/development.md) — repository
  layout, coding rules (standard library only, total functions, no
  `eval`/`exec`, no network or process code), how to add operators and domains,
  and how to run the tests.
- **Experiments:** follow the [experimentation guide](docs/experimentation.md) —
  state the hypothesis first, never tune on test tasks, change one thing per
  condition, report effort with accuracy and include negative results.
- **Documentation:** every number must come from a generated file in
  `experiments/results/`; every reference must be checkable.
- **Security issues:** do not open a public issue; see [SECURITY.md](SECURITY.md).

Before opening a pull request:

```bash
python -W error::ResourceWarning -m unittest discover -s tests
```

Changes that affect learning or evolution should come with evidence that they do
not cause regressions (for example, the relevant experiment before and after).
