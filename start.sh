#!/bin/bash
#
# Starts all backend microservices, meta-learner components, and the React frontend.
# Usage: ./start.sh        (normal mode)
#        ./start.sh test   (test mode — no frontend)

set -e

echo "============================================"
echo "  AutoML Workbench — Starting all services"
echo "============================================"
echo ""

(trap 'kill 0' SIGINT;

    # Flask API server
    poetry run python backend/flask/flask_server.py > flask_server.log 2>&1 &
    sleep 3

    # Optimizers
    poetry run python backend/optimizer/python/random_optimizer/random_optimizer.py > random_optimizer.log 2>&1 &
    poetry run python backend/optimizer/python/smac_optimizer/smac_optimizer.py > smac_optimizer.log 2>&1 &

    # Evaluator
    poetry run python backend/evaluator/python/sklearn_evaluator/sklearn_evaluator_servicer.py > evaluator.log 2>&1 &

    # Controllers
    poetry run python backend/controller/python/basic_controller/basic_controller.py > basic_controller.log 2>&1 &
    poetry run python backend/controller/python/hyperband_controller/hyperband_controller.py > hyperband_controller.log 2>&1 &
    poetry run python backend/controller/python/meta_learner_controller/meta_learner_controller.py > meta_learner_controller.log 2>&1 &

    # Meta-learner services
    poetry run python backend/meta_learner/performance_predictor/basic_performance_predictor.py > performance_predictor.log 2>&1 &
    poetry run python backend/meta_learner/warm_starter/basic_warm_starter.py > warm_starter.log 2>&1 &
    poetry run python backend/meta_learner/search_space_reduction/basic_search_space_reducer.py > search_space_reduction.log 2>&1 &

    # Java modules
    (cd backend/evaluator/java/MultilabelEvaluator/ && ./gradlew run > multilabelEvaluator.log 2>&1) &
    (cd backend/optimizer/java/GeneticOptimizer/ && ./gradlew run > geneticOptimizer.log 2>&1) &

    # Flask client
    poetry run python backend/flask/flask_client.py > flask_client.log 2>&1 &

    if [ "$1" == "test" ]; then
        echo "Running in test mode (no frontend)."
        echo "Press Ctrl+C to stop all services."
        wait
    else
        sleep 2
        cd frontend
        npm install --silent
        REACT_APP_FCP=50000 npm start
    fi
)
