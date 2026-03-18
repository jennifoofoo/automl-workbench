import argparse

import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.ensemble import GradientBoostingRegressor

from backend.meta_learner.performance_predictor.performance_predictor_service import PerformancePredictorService
from db.interface_pb2 import EvaluationReport, Candidates


class BasicPerformancePredictor(PerformancePredictorService):
    """
    Predicts candidate performance using a GradientBoostingRegressor surrogate model
    trained on a small set of initial evaluations.
    """

    def perform_initial_evaluations(self):
        """Evaluates an initial batch of candidates to gather training data for the surrogate."""
        candidates = self.request_candidates(50)
        for c in candidates.candidate:
            c.shareOfTrainingInstances = 0.80
        evaluation_report = self.evaluate_candidates(candidates)
        self.store_training_data(evaluation_report)
        self.logger.info("Initial evaluations complete (%d samples)", len(self.training_data))

    def train_surrogate_model(self):
        """Trains the GradientBoosting surrogate on collected evaluation data."""
        if not self.training_data:
            raise ValueError("No training data available.")

        X_numeric, y, categorical_features_list = self._prepare_training_data()
        X_combined = self.combine_features(X_numeric, categorical_features_list)
        X_train, X_test, y_train, y_test = train_test_split(
            X_combined, y, test_size=0.25, random_state=42
        )

        self.model = GradientBoostingRegressor(
            n_estimators=30,
            learning_rate=0.01,
            max_depth=2,
            min_samples_split=5,
            subsample=0.8,
            random_state=42,
        )
        self.model.fit(X_train, y_train)

        y_pred = self.model.predict(X_test)
        if np.any(np.isnan(y_pred)) or np.any(np.isinf(y_pred)):
            raise ValueError("Surrogate predictions contain NaN or infinite values.")

        self.logger.info("Surrogate model trained (R²=%.4f)", self.model.score(X_test, y_test))

    def getPredictedEvaluation(self, request: Candidates, context=None) -> EvaluationReport:
        if self.model is None:
            self.perform_initial_evaluations()
            self.train_surrogate_model()

        evaluation_report = EvaluationReport(report=[])
        for candidate in request.candidate:
            predicted = self._predict_performance(candidate)
            actual = self._evaluate_actual_performance(candidate)
            evaluation_report.report.append(
                self._create_evaluation_data(candidate, predicted, actual)
            )
        return evaluation_report

    def _predict_performance(self, candidate) -> float:
        feature_vector = self.create_feature_vector(candidate)
        return self.model.predict(feature_vector)[0]

    def _evaluate_actual_performance(self, candidate) -> float | None:
        response = self.eval_stub.evaluateCandidates(Candidates(candidate=[candidate]))
        for function in response.report[0].function:
            if function.name == self.optimization_function:
                return function.result
        return None

    def _prepare_training_data(self) -> tuple:
        X_numeric, y, categorical_list = [], [], []
        for numeric_features, categorical_features, performance in self.training_data:
            X_numeric.append([value for _, value in numeric_features])
            y.append(performance)
            categorical_list.append(categorical_features)

        X_numeric = np.array(X_numeric, dtype=object)
        y = np.array(y)
        valid = ~np.isnan(y) & ~np.isinf(y)
        return X_numeric[valid], y[valid], categorical_list


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Start the performance predictor service')
    parser.add_argument('--flask_server_port', '--fsp', default=50050, type=str)
    parser.add_argument('--start_with_standard_port', '--sp', action='store_true')
    args = parser.parse_args()

    predictor = BasicPerformancePredictor()
    if args.start_with_standard_port:
        predictor.serve(port=50056, flask_server_port=args.flask_server_port)
    else:
        predictor.start_metalearner_servicer(args.flask_server_port)
