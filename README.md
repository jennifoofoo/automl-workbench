# AutoML Workbench

A modular, distributed platform for automated machine learning (AutoML). The system solves the **Combined Algorithm Selection and Hyperparameter Optimization (CASH)** problem through a microservice architecture with pluggable optimizers, evaluators, and controllers.

I co-developed the base platform as part of a team during a software engineering project at LMU Munich (WiSe 2022/23), then extended it with a **meta-learning layer** as my Bachelor's thesis — adding warm starting, search space reduction, and performance prediction to accelerate the optimization process.

## My Contribution: Meta-Learning Layer

*Bachelor's thesis: "On the Usefulness of Meta-Learning for Automated Machine Learning" (LMU Munich, 2024)*

Building on the team's core platform, I designed and implemented the complete meta-learning extension:

### Warm Starter
Uses **k-Nearest Neighbors on OpenML meta-features** to find datasets similar to the current task, then transfers the best-performing hyperparameter configurations as starting points. Experiments showed speed-ups of up to **55x** vs. cold-start optimization.

### Search Space Reducer
Evaluates the historical performance of each algorithm component on similar datasets and **prunes low-performing components** from the search space, allowing the optimizer to focus on promising regions. Achieved up to **52x speed-up** on suitable datasets.

### Performance Predictor
Trains a **GradientBoostingRegressor surrogate model** on a small set of initial evaluations, then predicts candidate performance without running full evaluations — trading some accuracy for significant computational savings.

### Meta-Learner Controller
A new controller subclass that **orchestrates all three strategies** within the existing optimization loop: warm-start initialization, search space reduction before optimization, and surrogate-based candidate filtering during optimization.

### Meta-Learning Module Architecture

```
                     MetaLearnerService (base)
                     ├── gRPC microservice integration
                     ├── service registration
                     └── setup & configuration
                            │
             ┌──────────────┼──────────────────┐
             ▼              ▼                  ▼
     WarmStartingService  SSReductionService  PerfPredictorService
     (abstract base)      (abstract base)     (abstract base)
             │              │                        │
             ▼              ▼                        ▼
     BasicWarmStarter  BasicSSReducer        BasicPerfPredictor
     ├── k-NN dataset  ├── Component perf.   ├── GradientBoosting
     │   similarity    │   eval. on similar  │   surrogate model
     ├── OpenML run    │   datasets          ├── Feature extraction
     │   retrieval     └── Top-k component   │   (numeric + categorical)
     └── Config             selection        └── Surrogate predictions
         transfer
                     MetaLearnerHelper           MetaLearnerController
                     ├── Meta-feature retrieval   ├── Orchestrates all 3 strategies
                     ├── Feature normalization    ├── Warm-start → Reduce → Optimize
                     └── k-NN similarity search   └── Iterative or timed execution
```

### Files I wrote

```
backend/meta_learner/
├── meta_learner_service.py                          # Base microservice class
├── helper/MetaLearnerHelper.py                      # k-NN dataset similarity via OpenML
├── warm_starter/
│   ├── warm_starter_service.py                      # Abstract warm-starting base
│   └── basic_warm_starter.py                        # k-NN + OpenML config transfer
├── search_space_reduction/
│   ├── search_space_reduction_service.py            # Abstract search space reduction base
│   └── basic_search_space_reducer.py                # Historical performance-based pruning
└── performance_predictor/
    ├── performance_predictor_service.py              # Abstract surrogate model base
    └── basic_performance_predictor.py                # GradientBoosting surrogate

backend/controller/python/meta_learner_controller/
└── meta_learner_controller.py                        # Controller orchestrating all strategies
```

### Experimental Results

Tested on 4 OpenML datasets with Random and SMAC optimizers:

| Strategy | Best Speed-up | Notes |
|---|---|---|
| Warm Starting | **55x** (SMAC, dataset 1063) | Consistently improved convergence across all datasets |
| Search Space Reduction | **52x** (SMAC, dataset 44096) | Highly effective on suitable datasets, dataset-dependent |
| Performance Prediction | Computational savings | Reduced evaluation cost; accuracy below baseline |

## System Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    React Frontend                       │
│         (Configuration, Monitoring, Visualization)      │
└─────────────────────┬───────────────────────────────────┘
                      │ REST
┌─────────────────────▼───────────────────────────────────┐
│                  Flask API Server                        │
│            (Service Registry & Routing)                  │
└──────┬──────────────┬──────────────────┬────────────────┘
       │ gRPC         │ gRPC             │ gRPC
┌──────▼──────┐ ┌─────▼──────┐ ┌────────▼────────┐
│  Controller │ │  Optimizer │ │    Evaluator     │
│             │ │            │ │                  │
│ • Basic     │ │ • Random   │ │ • scikit-learn   │
│ • Hyperband │ │ • SMAC     │ │ • AMLTK          │
│ • Meta-     │ │ • Evolut.  │ │ • Multilabel     │
│   Learner ★ │ │ • Genetic  │ │   (Java/Weka)    │
└──────┬──────┘ └────────────┘ └──────────────────┘
       │ gRPC
┌──────▼──────────────────────────────────────────┐
│          Meta-Learner Layer ★                    │
│                                                  │
│ • Performance Predictor (surrogate model)        │
│ • Warm Starter (transfer from similar datasets)  │
│ • Search Space Reducer (component selection)     │
└──────────────────────┬───────────────────────────┘
                       │
              ┌────────▼────────┐
              │    MongoDB      │
              └─────────────────┘

★ = my Bachelor's thesis contribution
```

## Tech Stack

| Layer | Technologies |
|---|---|
| Frontend | React 18, Material UI, Recharts, vis-network |
| API | Flask, Flask-CORS |
| Communication | gRPC, Protocol Buffers |
| Optimization | SMAC, scikit-learn, XGBoost, AMLTK, PonyGE2 |
| Meta-Learning | OpenML, k-NN, GradientBoostingRegressor |
| Data | MongoDB, pandas, NumPy |
| Java | Gradle, Weka, Meka |
| Infrastructure | Docker, Docker Compose, Poetry |

## Project Structure

```
├── backend/
│   ├── flask/              # REST API server & client
│   ├── controller/python/  # Basic, Hyperband, Meta-Learner ★
│   ├── optimizer/
│   │   ├── python/         # Random, SMAC, Evolutionary
│   │   └── java/           # Genetic optimizer
│   ├── evaluator/
│   │   ├── python/         # scikit-learn, AMLTK
│   │   └── java/           # Multi-label evaluator (Weka/Meka)
│   ├── meta_learner/ ★     # Meta-learning services
│   └── test/
├── frontend/               # React application
├── db/                     # Protobuf, MongoDB, search spaces
├── docker-compose.yml
├── pyproject.toml
└── start.sh
```

## Getting Started

### Prerequisites

- Python 3.10+, Java SDK, Node.js, Docker, [Poetry](https://python-poetry.org/)

### Installation

```bash
poetry install
cd frontend && npm install && cd ..
docker-compose up -d mongodb
(cd backend/evaluator/java/MultilabelEvaluator && ./gradlew build)
(cd backend/optimizer/java/GeneticOptimizer && ./gradlew build)
```

### Running

```bash
./start.sh            # all services + frontend
./start.sh test       # backend only
```

### Testing

```bash
poetry run pytest backend/test/ -v
```

## License

Base platform: co-developed with a team at LMU Munich (SEP, WiSe 2022/23). Meta-learning extension: Jennifer Nikolovic, Bachelor's thesis, 2024.
