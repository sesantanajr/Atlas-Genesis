# Metacognition

> Source: [`metacognition/calibration.py`](https://github.com/sesantanajr/Atlas-Genesis/blob/main/atlas_genesis/metacognition/calibration.py) · Detailed note: [`docs/metacognition.md`](https://github.com/sesantanajr/Atlas-Genesis/blob/main/docs/metacognition.md)

In Atlas Genesis, "metacognition" means a set of **functional, measurable** abilities: estimating how likely a solution is to be right, noticing when the evidence is insufficient, knowing which strategies tend to work, and saying when further computation is unlikely to help. **Nothing here is claimed about awareness, consciousness, feelings or subjective experience**, and the existence of these mechanisms is not evidence of any of them.

## Calibrated confidence

Every solution receives a probability of being correct on *unseen* inputs, computed by a small logistic model over observable features of the solution:

| Feature | Definition | Prior weight |
|---|---|---|
| bias | 1 | +1.2 |
| size | program size ÷ 10 | −1.0 |
| examples | min(number of distinct examples, 10) ÷ 5 | +1.0 |
| ambiguous | 1 if more than one behaviour fits | −1.5 |
| behaviours | log₂(number of behaviours) | −0.4 |
| abstraction | 1 if a learned abstraction is used | +0.2 |
| recall | Reserved for older weight vectors | 0 |
| reuse | Reserved for older weight vectors | 0 |

```
confidence = σ(w · x)        σ(z) = 1 / (1 + e^(−z))
```

**The prior is explicit and documented**: small programs, many examples and no observed ambiguity suggest a correct generalisation (an Occam-style assumption). It is then **updated online from feedback** — by a teacher, a user calling `atlas.feedback(result, correct)`, or held-out tests — with stochastic gradient descent on the logistic loss (learning rate 0.05, L2 penalty 0.001), without any external library:

```
g = σ(w · x) − y            w_i ← w_i − 0.05 · (g · x_i + 0.001 · w_i)
```

The general weights above persist across sessions. Version 0.8.0 also uses a separate prior for checked integer sequences without learned operators. This estimate is capped at 0.95. A repeated feedback event updates neither population a second time. In a [synthetic test](https://github.com/sesantanajr/Atlas-Genesis/blob/main/experiments/continuity-review/REPORT.md), expected calibration error fell from 0.340 to 0.069 while the hit count stayed at 157/239. These measurements cover the tested distribution.

## Measuring honesty

| Metric | Definition |
|---|---|
| Brier score | mean of (confidence − outcome)² over solved tasks |
| Expected calibration error (ECE) | Naeini et al. (2015), 10 equal-width bins: Σ (bin size ÷ n) · \|accuracy − mean confidence\| |
| Reliability table | per bin (5 bins): count, mean confidence, observed accuracy |

The benchmark harness reports these for the **learned** calibrator and for the **prior** on the same test tasks, so the effect of learning from feedback is visible — including when it does not help.

## Knowing what it does not know

| Ability (specification §14) | v0.1 mechanism |
|---|---|
| What it knows | recall and reuse of verified procedures; confidence |
| What it does not know | explicit `limitation` when no consistent program is found, with the closest partial hypothesis |
| When information is insufficient | ambiguity analysis: several behaviours fit → lower confidence and a disambiguating **query** |
| Which hypotheses need checking | the query is precisely the input whose answer would discriminate between them |
| Which strategies worked better | strategy monitor (below) |
| Which errors were made before | episodes marked incorrect are excluded from recall, reuse and compilation; rejected abstraction templates are remembered |
| When a solution must be revisited | unsolved tasks are retried after the library improves |
| When further processing is not worth it | stopping rules of the [Elastic Cognitive Engine](https://github.com/sesantanajr/Atlas-Genesis/wiki/Elastic-Cognitive-Engine) |

## Strategy monitor

The strategy monitor keeps, for every (domain, budget tier) pair, how often that tier produced a solution, with a uniform Beta(1, 1) prior:

```
p_success(domain, tier) = (successes + 1) / (attempts + 2)
```

The engine can refuse to escalate to a tier whose expected success probability is below `min_escalation_probability`. The default is 0 — always escalate — because a premature refusal is a silent loss of competence; the knob exists so that its trade-off can be measured.

## Limitations

- The features are coarse; they say nothing about *which* hypothesis is right, only how much to trust the chosen one.
- The calibrator needs feedback to improve; without it, confidence stays at the prior.
- Confidence is reported, but in v0.1 it does not yet steer decisions (for example, asking for more examples automatically when confidence is low).
- Recall answers skip the ambiguity analysis, and so do reuse answers unless `verify_reuse` is on (the world model turns it on); their confidence then relies on the prior weights for those strategies.
