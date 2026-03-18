import logging
import time
import argparse

from backend.meta_learner.performance_predictor.basic_performance_predictor import BasicPerformancePredictor
from backend.meta_learner.performance_predictor.performance_predictor_service import PerformancePredictorService
from backend.meta_learner.warm_starter.basic_warm_starter import BasicWarmStarter
from backend.meta_learner.warm_starter.warm_starter_service import WarmStartingService
from backend.meta_learner.search_space_reduction.search_space_reduction_service import SearchSpaceReductionService
from backend.meta_learner.search_space_reduction.basic_search_space_reducer import BasicSearchSpaceReducer
from db.interface_pb2 import (
    ConfigOptions, OptimizationFunction, SuccessReport, ConfigurableParameter,
    NumericalValue, EvaluationReport, CategoricalDomain, emptyMessage,
    Candidates, PortAddresses, SetUpRequest, CandidateRequest, SearchSpace, SearchSpaceRequest,
)
from backend.controller.python.controller_service import ControllerService

logger = logging.getLogger(__name__)


class MetaLearnerController(ControllerService):
    config = [
        ConfigurableParameter(name="number_of_candidates", nonSetParameter=emptyMessage(), paramType=ConfigurableParameter.INTEGER, min=NumericalValue(intValue=1)),
        ConfigurableParameter(name="share_of_training_instances", nonSetParameter=emptyMessage(), paramType=ConfigurableParameter.DOUBLE, min=NumericalValue(doubleValue=0.0), max=NumericalValue(doubleValue=1.0)),
        ConfigurableParameter(name="timed_or_iterative", nonSetParameter=emptyMessage(), paramType=ConfigurableParameter.CATEGORICAL, catDomain=CategoricalDomain(catValues=["iterative", "timed"])),
        ConfigurableParameter(name="number_of_iterations", nonSetParameter=emptyMessage(), paramType=ConfigurableParameter.INTEGER, min=NumericalValue(intValue=1)),
        ConfigurableParameter(name="time_in_minutes", nonSetParameter=emptyMessage(), paramType=ConfigurableParameter.DOUBLE, min=NumericalValue(doubleValue=1.0)),
        ConfigurableParameter(name="Meta Learner", paramType=ConfigurableParameter.CATEGORICAL, nonSetParameter=emptyMessage(), catDomain=CategoricalDomain(catValues=["Warm Starter", "Performance Predictor", "Search Space Reduction"])),
        ConfigurableParameter(name="number_of_warm_starting_candidates", nonSetParameter=emptyMessage(), paramType=ConfigurableParameter.INTEGER, min=NumericalValue(intValue=1)),
        ConfigurableParameter(name="unknown_components_mode", nonSetParameter=emptyMessage(), paramType=ConfigurableParameter.CATEGORICAL, catDomain=CategoricalDomain(catValues=["include", "discard"])),
    ]
    meta_learner = None
    search_space = None
    warmstarting_candidates = None
    number_of_warm_starting_candidates = None
    unknown_components_mode = None

    def singleRun(self, run_id: float = 0.0) -> EvaluationReport:
        optimizer_response = self.receive_candidates(
            self.config[0].intValue, self.evaluated_candidates, self.warmstarting_candidates
        )
        optimizer_response.runId = run_id
        for c in optimizer_response.candidate:
            c.shareOfTrainingInstances = self.config[1].doubleVal

        if isinstance(self.meta_learner, PerformancePredictorService):
            self._handle_performance_prediction(optimizer_response)
        else:
            self.evaluated_candidates = self.receive_evaluations(optimizer_response)
        return self.evaluated_candidates

    def _handle_warm_start(self):
        if isinstance(self.meta_learner, WarmStartingService):
            evaluation_report = self.receive_warmstarting_candidates(
                self.number_of_warm_starting_candidates
            )
            if evaluation_report:
                self.warmstarting_candidates = evaluation_report

    def _handle_search_space_reduction(self):
        if isinstance(self.meta_learner, SearchSpaceReductionService):
            self.search_space = self.receive_reduced_search_space()
        else:
            self.search_space = self.eva_stub.getSearchSpace(emptyMessage())

    def _handle_performance_prediction(self, optimizer_response):
        predicted = self.receive_predicted_evaluation(optimizer_response)
        if predicted:
            self.evaluated_candidates = predicted

    def run(self, run_id: float = time.time()) -> EvaluationReport:
        self.evaluated_candidates = None
        self._handle_search_space_reduction()
        self._handle_warm_start()

        if self.config[3].stringval == "iterative":
            return self._run_iterative(run_id)
        return self._run_timed(run_id)

    def _run_iterative(self, run_id) -> EvaluationReport:
        aggregated = EvaluationReport(report=[])
        if self.warmstarting_candidates:
            aggregated.report.extend(self.warmstarting_candidates.report)

        num_iterations = self.config[4].intValue
        if self.warmstarting_candidates:
            num_iterations -= len(self.warmstarting_candidates.report)

        for _ in range(num_iterations):
            report = self.singleRun(run_id)
            aggregated.report.extend(report.report)
            self.warmstarting_candidates = None
        return aggregated

    def _run_timed(self, run_id) -> EvaluationReport:
        endtime = time.time() + 60.0 * 60
        aggregated = EvaluationReport(report=[])
        if self.warmstarting_candidates:
            aggregated.report.extend(self.warmstarting_candidates.report)

        while time.time() < endtime:
            report = self.singleRun(run_id)
            aggregated.report.extend(report.report)
            self.warmstarting_candidates = None
        return aggregated

    def getControllerConfig(self, request: emptyMessage, context=None) -> ConfigOptions:
        return ConfigOptions(parameters=self.config)

    def setControllerConfig(self, request: ConfigurableParameter, context=None) -> SuccessReport:
        timed_or_iterative = ''
        for i, parameter in enumerate(self.config):
            if parameter.name == request.name:
                self.config[i] = request
            if parameter.name == "timed_or_iterative" and self.config[i].WhichOneof("value") != "nonSetParameter":
                timed_or_iterative = self.config[i].stringval
            elif parameter.name == "number_of_iterations" and self.config[i].WhichOneof("value") != "nonSetParameter":
                timed_or_iterative = "iterative"
            elif parameter.name == "time_in_minutes" and self.config[i].WhichOneof("value") != "nonSetParameter":
                timed_or_iterative = "timed"

        self._update_config(timed_or_iterative)
        return SuccessReport(success=True, updatedConfigOptions=ConfigOptions(parameters=self.config))

    def _update_config(self, timed_or_iterative: str):
        common_params = {
            "number_of_candidates", "share_of_training_instances",
            "Meta Learner", "number_of_warm_starting_candidates", "timed_or_iterative",
        }
        config = []
        for parameter in self.config:
            if parameter.name in common_params:
                if parameter.name == "timed_or_iterative" and parameter.WhichOneof("value") == "nonSetParameter":
                    cat_value = "iterative" if timed_or_iterative == "iterative" else "timed"
                    config.append(ConfigurableParameter(
                        name="timed_or_iterative", nonSetParameter=emptyMessage(),
                        paramType=ConfigurableParameter.CATEGORICAL,
                        catDomain=CategoricalDomain(catValues=[cat_value]),
                    ))
                else:
                    config.append(parameter)
            elif timed_or_iterative == "timed" and parameter.name == "time_in_minutes":
                config.append(parameter)
            elif timed_or_iterative == "iterative" and parameter.name == "number_of_iterations":
                config.append(parameter)

        if timed_or_iterative not in ("iterative", "timed"):
            config.extend([
                ConfigurableParameter(name="timed_or_iterative", nonSetParameter=emptyMessage(),
                                      paramType=ConfigurableParameter.CATEGORICAL,
                                      catDomain=CategoricalDomain(catValues=["iterative", "timed"])),
                ConfigurableParameter(name="number_of_iterations", nonSetParameter=emptyMessage(),
                                      paramType=ConfigurableParameter.INTEGER, min=NumericalValue(intValue=1)),
                ConfigurableParameter(name="time_in_minutes", nonSetParameter=emptyMessage(),
                                      paramType=ConfigurableParameter.DOUBLE, min=NumericalValue(doubleValue=1.0)),
            ])
        self.config = config

    def resetControllerConfig(self, request, context=None) -> ConfigOptions:
        self.config = [
            ConfigurableParameter(name="number_of_candidates", nonSetParameter=emptyMessage(), paramType=ConfigurableParameter.INTEGER, min=NumericalValue(intValue=1)),
            ConfigurableParameter(name="share_of_training_instances", nonSetParameter=emptyMessage(), paramType=ConfigurableParameter.DOUBLE, min=NumericalValue(doubleValue=0.0), max=NumericalValue(doubleValue=1.0)),
            ConfigurableParameter(name="timed_or_iterative", nonSetParameter=emptyMessage(), paramType=ConfigurableParameter.CATEGORICAL, catDomain=CategoricalDomain(catValues=["iterative", "timed"])),
            ConfigurableParameter(name="number_of_iterations", nonSetParameter=emptyMessage(), paramType=ConfigurableParameter.INTEGER, min=NumericalValue(intValue=1)),
            ConfigurableParameter(name="time_in_minutes", nonSetParameter=emptyMessage(), paramType=ConfigurableParameter.DOUBLE, min=NumericalValue(doubleValue=1.0)),
            ConfigurableParameter(name="Meta Learner", paramType=ConfigurableParameter.CATEGORICAL, nonSetParameter=emptyMessage(), catDomain=CategoricalDomain(catValues=["Warm Starter", "Performance Predictor", "Search Space Reduction"])),
            ConfigurableParameter(name="number_of_warm_starting_candidates", nonSetParameter=emptyMessage(), paramType=ConfigurableParameter.INTEGER, min=NumericalValue(intValue=1)),
            ConfigurableParameter(name="unknown_components_mode", nonSetParameter=emptyMessage(), paramType=ConfigurableParameter.CATEGORICAL, catDomain=CategoricalDomain(catValues=["include", "discard"])),
        ]
        return ConfigOptions(parameters=self.config)

    def setUpMetaLearner(self, request):
        meta_learner_choice = self._get_config_value("Meta Learner")
        if meta_learner_choice == "Warm Starter":
            self.meta_learner = BasicWarmStarter()
        elif meta_learner_choice == "Performance Predictor":
            self.meta_learner = BasicPerformancePredictor()
        elif meta_learner_choice == "Search Space Reduction":
            self.meta_learner = BasicSearchSpaceReducer()

        search_space = self.eva_stub.getSearchSpace(emptyMessage())
        label = self.eva_stub.getLabel(emptyMessage())
        datasetinfo = self.eva_stub.getDatasetInfo(emptyMessage())

        num_warm = self._get_config_int("number_of_warm_starting_candidates", default=10)
        components_mode = self._get_config_value("unknown_components_mode") or "include"

        setup_request = SetUpRequest(
            searchSpace=search_space,
            label=label,
            functions=OptimizationFunction(optimizationFunctions=["sklearn.metrics.accuracy_score"]),
            datasetinfo=datasetinfo,
            evaluatorPort=request.evaluatorPort,
            optimizerPort=request.optimizerPort,
            number_of_warm_starting_candidates=num_warm,
            components_mode=components_mode,
        )
        self.meta_learner.setUp(setup_request)

    def receive_warmstarting_candidates(self, num_candidates) -> EvaluationReport:
        if isinstance(self.meta_learner, WarmStartingService):
            return self.meta_learner.getWarmstartingCandidates(
                CandidateRequest(numberOfCandidates=num_candidates)
            )
        return EvaluationReport(report=[])

    def receive_predicted_evaluation(self, candidates) -> EvaluationReport:
        if isinstance(self.meta_learner, PerformancePredictorService):
            return self.meta_learner.getPredictedEvaluation(candidates)
        return EvaluationReport(report=[])

    def receive_reduced_search_space(self) -> SearchSpace:
        self.search_space = self.eva_stub.getSearchSpace(emptyMessage())
        if isinstance(self.meta_learner, SearchSpaceReductionService):
            request = SearchSpaceRequest(searchSpace=self.search_space, mode=self.unknown_components_mode)
            return self.meta_learner.getReducedSearchSpace(request)
        return self.search_space

    def runController(self, request: PortAddresses, context=None) -> EvaluationReport:
        self.setUpController(request)
        self.setUpMetaLearner(request)
        return self.run(run_id=time.time())

    def setUp(self, request: SetUpRequest, context=None) -> SuccessReport:
        self.string_search_space = request.searchSpace.components
        self.search_space_name = request.searchSpace.nameOfSearchSpace
        self.label = request.label.name_of_label
        self.optimization_functions = request.functions.optimizationFunctions
        return SuccessReport(success=True)

    def receive_candidates(self, number_of_candidates, feedback: EvaluationReport = None,
                           warmstarting_candidates=None) -> Candidates:
        if feedback:
            request = CandidateRequest(numberOfCandidates=number_of_candidates, evaluationReport=feedback)
        else:
            label = self.eva_stub.getLabel(emptyMessage())
            functions = self.eva_stub.getOptimizationFunction(emptyMessage())
            self.opt_stub.setUp(SetUpRequest(searchSpace=self.search_space, label=label, functions=functions))
            request = CandidateRequest(numberOfCandidates=number_of_candidates, evaluationReport=warmstarting_candidates)
        try:
            return self.opt_stub.requestCandidates(request)
        except Exception as e:
            logger.error("Failed to receive candidates: %s", e)
            return Candidates(candidate=[])

    def _get_config_value(self, name: str) -> str | None:
        for param in self.config:
            if param.name == name and param.WhichOneof("value") != "nonSetParameter":
                return param.stringval
        return None

    def _get_config_int(self, name: str, default: int = 0) -> int:
        for param in self.config:
            if param.name == name and param.WhichOneof("value") != "nonSetParameter":
                return param.intValue
        return default


def main():
    parser = argparse.ArgumentParser(description='Start the meta-learner controller')
    parser.add_argument('--flask_server_port', '--fsp', default='50050', type=str)
    parser.add_argument('--start_with_standard_port', '--sp', action='store_true')
    args = parser.parse_args()

    controller = MetaLearnerController()
    if args.start_with_standard_port:
        controller.serve(port=50053, flask_server_port=args.flask_server_port)
    else:
        controller.start_controller_servicer(args.flask_server_port)


if __name__ == "__main__":
    main()
