# Controllers

The controller orchestrates the AutoML optimization loop by coordinating the optimizer and evaluator modules.

## Available Controllers

| Controller | Description |
|---|---|
| **BasicController** | Standard optimization loop — requests candidates from the optimizer, sends them to the evaluator, and feeds results back |
| **HyperbandController** | Implements the Hyperband algorithm for efficient resource allocation during evaluation |
| **MetaLearnerController** | Extends the basic controller with meta-learning capabilities (warm starting, search space reduction, performance prediction) |

## Running a Controller

From the project root:

```bash
poetry run python backend/controller/python/basic_controller/basic_controller.py
poetry run python backend/controller/python/hyperband_controller/hyperband_controller.py
poetry run python backend/controller/python/meta_learner_controller/meta_learner_controller.py
```

Each controller registers itself with the Flask server on startup and discovers available optimizers and evaluators automatically.

## Building a New Controller

Extend the `ControllerService` base class and implement:
- `run()` — the main optimization loop
- `getControllerConfig()` / `setControllerConfig()` — configuration management

Everything else (gRPC service registration, component discovery) is handled by the parent class.
