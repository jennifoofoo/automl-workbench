# AutoML Workbench

A distributed platform for automated machine learning (AutoML) that solves combined algorithm selection and hyperparameter optimization (CASH) across separate optimizer, evaluator, and controller services.

I built the base platform with a team at LMU Munich during a software engineering practical (WiSe 2022/23) and extended it with a meta-learning layer for my Bachelor's thesis ("On the Usefulness of Meta-Learning for Automated Machine Learning", LMU Munich, 2024).

## Meta-learning extension (my thesis)

All code I added lives under `backend/meta_learner/` and `backend/controller/python/meta_learner_controller/`.

- **Warm starter** (`warm_starter/`): finds similar OpenML datasets with k-NN on meta-features and uses their best historical hyperparameter configurations as starting points.
- **Search space reducer** (`search_space_reduction/`): checks how each algorithm component performed on similar datasets and drops weak components before optimization starts.
- **Performance predictor** (`performance_predictor/`): trains a `GradientBoostingRegressor` surrogate on initial evaluations to filter candidates without running full evaluations.
- **Controller & helper** (`meta_learner_controller.py`, `helper/MetaLearnerHelper.py`): runs warm starting, reduction, and surrogate filtering inside the optimization loop, either for a fixed number of iterations or a time budget.

### Results

Tested on 4 OpenML datasets with Random and SMAC optimizers:

| Strategy | Effect | Notes |
|---|---|---|
| Warm starting | Faster convergence | Helped on all 4 datasets |
| Search space reduction | Faster on some datasets | Depends on the dataset |
| Performance prediction | Lower evaluation cost | Saved compute, but accuracy stayed below baseline |

## Architecture

```mermaid
flowchart TB
  FE[React frontend] -->|REST| API[Flask API]
  API -->|gRPC| CTRL[Controller: Basic, Hyperband, Meta-Learner]
  API -->|gRPC| OPT[Optimizer: Random, SMAC, Evolutionary, Genetic]
  API -->|gRPC| EVAL[Evaluator: scikit-learn, AMLTK, Weka/Meka]
  CTRL -->|gRPC| ML[Meta-Learner: Warm Starter, Reducer, Predictor]
  ML --> DB[(MongoDB)]
```

Stack: Python 3.10+, Flask, gRPC, Protobuf, SMAC, scikit-learn, XGBoost, AMLTK, PonyGE2, OpenML, MongoDB, Java (Gradle, Weka, Meka), React 18 (Material UI, Recharts, vis-network), Docker, Poetry.

## Running locally

Prerequisites: Python 3.10+, Java SDK, Node.js, Docker, [Poetry](https://python-poetry.org/).

```bash
poetry install
cd frontend && npm install && cd ..
docker-compose up -d mongodb
(cd backend/evaluator/java/MultilabelEvaluator && ./gradlew build)
(cd backend/optimizer/java/GeneticOptimizer && ./gradlew build)
```

Start everything (or backend only):

```bash
./start.sh
./start.sh test
```

Run tests:

```bash
poetry run pytest backend/test/ -v
```

## License

Base platform: co-developed with a team at LMU Munich (SEP, WiSe 2022/23). Meta-learning extension: Jennifer Nikolovic, Bachelor's thesis, 2024.
