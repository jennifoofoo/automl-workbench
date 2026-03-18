import json
from abc import abstractmethod

import numpy as np
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import OneHotEncoder

from backend.meta_learner.meta_learner_service import MetaLearnerService
from db.interface_pb2 import (
    CandidateRequest, Candidates, EvaluationData, EvaluationReport,
    Function, SetUpRequest, SuccessReport,
)


class PerformancePredictorService(MetaLearnerService):
    """
    Base service for performance prediction using a surrogate model.

    Provides feature extraction from hyperparameter configurations,
    one-hot encoding for categorical features, and candidate evaluation.
    Subclasses implement the actual prediction logic.
    """

    def __init__(self):
        super().__init__()
        self.model = None
        self.training_data: list = []
        self.optimization_function: str = None
        self.onehot_encoders: dict = {}
        self.imputer = SimpleImputer(strategy='mean')
        self.max_features: int = 0

    def setUp(self, request: SetUpRequest, context=None) -> SuccessReport:
        super().setUp(request=request, context=context)
        self.optimization_function = request.functions.optimizationFunctions[0]
        return SuccessReport(success=True)

    @abstractmethod
    def getPredictedEvaluation(self, request: Candidates, context=None) -> EvaluationReport:
        """Predicts evaluation results for candidates. Must be implemented by subclass."""

    def request_candidates(self, number_of_candidates: int) -> Candidates:
        request = CandidateRequest(numberOfCandidates=number_of_candidates)
        response = self.opt_stub.requestCandidates(request)
        if not response.candidate:
            self.logger.warning("Received empty candidate list from optimizer")
        return response

    def evaluate_candidates(self, candidates: Candidates) -> EvaluationReport:
        return self.eval_stub.evaluateCandidates(candidates)

    def store_training_data(self, evaluation_report: EvaluationReport):
        """Extracts features and performance from evaluation results for surrogate training."""
        for eval_data in evaluation_report.report:
            numeric_features, categorical_features, _ = self.extract_hyperparameter_features(
                eval_data.candidate.componentDescription
            )
            performance = self._get_performance(eval_data)
            if performance is not None and not np.isnan(performance):
                self.training_data.append((numeric_features, categorical_features, performance))
                self._update_onehot_encoders(categorical_features)

    def extract_hyperparameter_features(self, component_description: str) -> tuple:
        """Extracts numerical and categorical features from a component description JSON."""
        component = json.loads(component_description)
        param_values = component.get("parameterValues", {})
        parameters = component.get("component", {}).get("parameters", [])

        numeric_features = []
        categorical_features = []

        for param in parameters:
            name = param["name"]
            param_type = param["type"]
            value = param_values.get(name, param["default"])

            if param_type == "cat":
                categorical_features.append((name, str(value).replace('"', ''), param["values"]))
            elif param_type in ("int", "float", "double"):
                numeric_features.append((name, float(value)))
            else:
                numeric_features.append((name, 0))

        return numeric_features, categorical_features, component["component"]["name"]

    def create_feature_vector(self, candidate) -> np.ndarray:
        """Creates a combined numeric + one-hot-encoded feature vector for a candidate."""
        numeric_features, categorical_features, _ = self.extract_hyperparameter_features(
            candidate.componentDescription
        )
        feature_vector = [value for _, value in numeric_features]

        for name, value, _ in categorical_features:
            encoder = self.onehot_encoders[name]
            encoded = encoder.transform(np.array([value]).reshape(-1, 1)).flatten()
            feature_vector.extend(encoded)

        while len(feature_vector) < self.max_features:
            feature_vector.append(0)

        return self.imputer.transform([feature_vector])

    def combine_features(self, X_numeric: np.ndarray, categorical_features_list: list) -> np.ndarray:
        """Combines numeric and one-hot-encoded categorical features into a single matrix."""
        cat_encoded_list = []
        for cf in categorical_features_list:
            encoded = []
            for name, value, _ in cf:
                encoder = self.onehot_encoders[name]
                encoded.extend(encoder.transform(np.array([value]).reshape(-1, 1)).flatten())
            cat_encoded_list.append(encoded)

        X_combined = []
        for i, numeric in enumerate(X_numeric):
            X_combined.append(np.hstack((numeric, cat_encoded_list[i])))

        self.max_features = max(len(vec) for vec in X_combined)
        for i in range(len(X_combined)):
            while len(X_combined[i]) < self.max_features:
                X_combined[i] = np.append(X_combined[i], 0)

        X_combined = np.array(X_combined, dtype=object)
        X_combined = self.imputer.fit_transform(X_combined)

        if np.any(np.isnan(X_combined)) or np.any(np.isinf(X_combined)):
            raise ValueError("Combined feature matrix contains NaN or infinite values.")

        return X_combined

    def _get_performance(self, evaluation_data) -> float | None:
        for function in evaluation_data.function:
            if function.name == self.optimization_function:
                return function.result
        return None

    def _update_onehot_encoders(self, categorical_features: list):
        for name, value, values in categorical_features:
            if name not in self.onehot_encoders:
                self.onehot_encoders[name] = OneHotEncoder(sparse_output=False, handle_unknown='ignore')
                self.onehot_encoders[name].fit(np.array(values).reshape(-1, 1))

    def _create_evaluation_data(self, candidate, predicted_performance: float,
                                actual_performance: float) -> EvaluationData:
        return EvaluationData(
            candidate=candidate,
            function=[
                Function(name=f"{self.optimization_function}_predicted", result=predicted_performance),
                Function(name=f"{self.optimization_function}_actual", result=actual_performance),
            ],
            evaluationStatus=EvaluationData.status.SUCCESSFUL,
        )
