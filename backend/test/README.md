# Tests

Unit and integration tests for the backend services.

## Running Tests

```bash
poetry run pytest backend/test/ -v
```

## Test Coverage

```bash
poetry run python -m coverage run -m pytest backend/test/
poetry run python -m coverage report
```

## Test Files

| Test | What it covers |
|---|---|
| `test_controller_service.py` | Controller gRPC service integration |
| `test_random_optimizer.py` | Random optimizer candidate generation |
| `test_serialization.py` | Protobuf serialization / deserialization |
| `test_evaluator.py` | Evaluator pipeline execution |
| `test_evaluator_servicer.py` | Evaluator gRPC service |
| `test_hyperband.py` | Hyperband resource allocation |
| `test_dataencapsulation.py` | Data transfer objects |
| `test_openML.py` | OpenML dataset integration |
