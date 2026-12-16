# World Model

> Source: [`world_model/model.py`](https://github.com/sesantanajr/Atlas-Genesis/blob/main/atlas_genesis/world_model/model.py) · Demo: [`examples/world_model_demo.py`](https://github.com/sesantanajr/Atlas-Genesis/blob/main/examples/world_model_demo.py)

## Incident chronology in 0.8.0

The [read-only planner](https://github.com/sesantanajr/Atlas-Genesis/wiki/Monitoring-and-Continuity) keeps the calculated threshold separate from the observation time. A reported change after the threshold cannot explain the initial delay if the report is accurate. An earlier change leaves several explanations possible. Missing readings leave an incident unresolved.

## Experimental world model

The v0.1 world model learns **how actions change the state of an environment**, then uses that knowledge to predict, simulate, plan and answer counterfactual questions. It is deliberately built from the same machinery as everything else: the effect of each action is induced as an **ACR program** mapping a state to the next state, by the same reasoning engine, stored in the same memory and helped by the same library of abstractions. There is no separate world-model network.

## Learning from interventions

```mermaid
flowchart LR
    O["Intervene: choose a state, perform an action, observe the result"] --> I["Induce a program for the action with the same engine"]
    I --> Q{"Do competing hypotheses disagree?"}
    Q -->|yes: run the query state as a new experiment| O
    Q -->|no| M["Use the model: predict, simulate, plan, counterfactuals"]
```

- **Interventional data.** The model chooses the states and the actions; it does not learn from passive co-occurrence. Every observation is a controlled experiment `(state, action) → next state`.
- **Active experiments.** If several programs explain the observations equally well, the engine proposes a disambiguating state (its *query*). The model runs that experiment in the environment, adds the observation and induces again — up to 3 experiments per action by default — instead of guessing.
- **Experience is a hypothesis, too.** Induction runs with `verify_reuse=True`: when a procedure learned elsewhere happens to fit the observations, competing programs are still searched for, so prior experience cannot silently replace an experiment (`test_runs_experiments_when_hypotheses_disagree`).
- **Confidence.** Each learned action carries the calibrated confidence of its program.

## Using the model

| Capability | Method | How it works |
|---|---|---|
| Prediction | `predict(state, action)` | run the compiled action program |
| Simulation | `simulate(state, plan)` | chain predictions; returns the trajectory |
| Planning | `plan(start, goal, max_depth=6, max_nodes=50_000)` | breadth-first search over *predicted* states; returns a shortest plan or nothing |
| Counterfactuals | `counterfactual(start, plan, step, alternative)` | replace the action at one step, simulate both histories, report where they diverge and whether the outcome differs |
| Evaluation | `accuracy(env, states)` | fraction of correct one-step predictions on held-out states |

Planning and counterfactual reasoning happen entirely inside the model — the system can examine the consequences of a decision before acting.

## Example: a warehouse with hidden rules

The environment in [`examples/world_model_demo.py`](https://github.com/sesantanajr/Atlas-Genesis/blob/main/examples/world_model_demo.py) keeps a sorted stock; its rules are hidden from Atlas Genesis. After exploring from four seed states (small-4gb profile), the model induced:

| Action | Learned program | Meaning |
|---|---|---|
| `receive_3` | `(sort (cons 3 x0))` | add an item of size 3, keep the stock sorted |
| `ship_smallest` | `(tail (sort x0))` | remove the smallest item |
| `double_stock` | `(map &double x0)` | double every item |

- One-step prediction accuracy on four unseen states: 1.0.
- Plan from `(1, 3)` to `(3, 6)`: `ship_smallest → double_stock → receive_3` — the shortest plan; executed in the real environment it reaches the goal.
- Counterfactual: starting from `(3, 1)` with the plan `receive_3, double_stock`, the outcome is `(2, 6, 6)`; had the second action been `ship_smallest`, it would have been `(3, 3)`.

The same scenario, under different action names, is part of the unit tests (`test_learns_dynamics_from_interventions`, `test_plans_with_the_learned_model`, `test_counterfactual`).

## Correlation is not causation

The specification insists on not confusing correlation with causality. In v0.1 the distinction is handled by the data-collection regime: the model learns only from interventions it performs itself in deterministic, fully observable environments, so an induced action program describes what the action *does* on the states it was tried on. Generalisation to unseen states remains an inductive bet, which is why accuracy is always measured on held-out states. Causal discovery from passive, observational data — where confounding is the central problem — is not attempted.

## Scope and limitations (v0.1)

- **Deterministic and fully observable** environments only; states must be ACR values (integers, lists, strings, grids).
- **Parameterless actions**; no continuous dynamics, no stochastic effects, no partial observability, no other agents.
- **Expressiveness inherits ACR's limits**: dynamics that require folds, zips or recursion cannot be learned.
- **Exhaustive planning**: breadth-first search is exact but only practical for short horizons and small branching.
- **Not persisted as such**: the action → program table lives in the `WorldModel` object; the induction episodes are in memory, so re-inducing from the same observations after a restart is answered by recall.

Stochastic world models, partial observability and interventional causal discovery are on the [Roadmap](https://github.com/sesantanajr/Atlas-Genesis/wiki/Roadmap).
