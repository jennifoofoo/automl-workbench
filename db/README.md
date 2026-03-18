# Database & Communication Layer

## gRPC / Protocol Buffers

All inter-service communication uses gRPC with Protocol Buffers. The service definitions are in `interface.proto`.

### Regenerating Python stubs

From the project root:

```bash
poetry run python -m grpc_tools.protoc --proto_path=. ./db/interface.proto --python_out=. --grpc_python_out=. --pyi_out=.
```

If you modify `interface.proto`, also copy it to the Java modules:
- `backend/optimizer/java/GeneticOptimizer/src/main/proto/`
- `backend/evaluator/java/MultilabelEvaluator/src/main/proto/`

Then rebuild the Gradle projects with `./gradlew build`.

## MongoDB

A MongoDB instance stores evaluation results and search space definitions.

### Setup

```bash
docker-compose up --build -d mongodb
```

### Connection

```bash
mongosh --username evaluator --authenticationDatabase automl
```

### Data

- `db/data/classification/` — classification algorithm search spaces (JSON)
- `db/data/regression/` — regression algorithm search spaces (JSON)
- `db/data/preprocessing/` — preprocessing pipeline definitions
- `db/data/scores/` — stored performance scores
- `db/data/mongo_connector.py` — Python helper for importing data into MongoDB
