import grpc
import logging
import db.interface_pb2 as interface_pb2
import backend.evaluator.python.sklearn_evaluator.evaluator as evaluator_cl
from backend.evaluator.python.evaluator_service import EvaluatorService
import argparse


class EvaluatorServicer(EvaluatorService):
    def __init__(self):
        super().__init__(evaluator_cl.Evaluator())

    def evaluateCandidates(self, candidates: interface_pb2.Candidates, context=None) -> interface_pb2.EvaluationReport:
        if len(candidates.candidate) == 0:
            context.abort(grpc.StatusCode.INVALID_ARGUMENT, "List of Candidates is empty")
        return self.evaluator.evaluateCandidates(candidates)

    def getEvaluatorConfig(self, request: interface_pb2.emptyMessage, context=None) -> interface_pb2.ConfigOptions:
        configOptions = interface_pb2.ConfigOptions()
        for key in self.evaluator.config:
            configOptions.parameters.append(self.evaluator.config[key])
        return configOptions

    def setEvaluatorConfig(self, request: interface_pb2.ConfigurableParameter, context=None) -> interface_pb2.SuccessReport:
        (_success, _err) = self.evaluator.setEvaluatorConfig(request)
        logging.info("Evaluator config updated: %s", self.evaluator.config)
        configOptions = interface_pb2.ConfigOptions()
        for key in self.evaluator.config:
            configOptions.parameters.append(self.evaluator.config[key])
        return interface_pb2.SuccessReport(success=_success, errorDescription=_err, updatedConfigOptions=configOptions)

    def resetEvaluatorConfig(self, request: interface_pb2.emptyMessage, context=None) -> interface_pb2.ConfigOptions:
        self.evaluator = evaluator_cl.Evaluator()
        configOptions = interface_pb2.ConfigOptions()
        for key in self.evaluator.config:
            configOptions.parameters.append(self.evaluator.config[key])
        return configOptions

    def getSearchSpace(self, request: interface_pb2.emptyMessage, context=None) -> interface_pb2.SearchSpace:
        logging.info("config in search space")
        logging.info(self.evaluator.config)
        logging.info("test")
        logging.info(self.evaluator.config['classification_or_regression'].stringval)

        if self.evaluator.config['classification_or_regression'].stringval == 'CLASSIFICATION':
            logging.info("class")
            searchSpace = self.evaluator.class_search_space
            path = self.evaluator.class_search_space_path

        else:
            logging.info("reg")
            searchSpace = self.evaluator.reg_search_space
            path = self.evaluator.reg_search_space_path

        logging.info("path")
        logging.info(path)
        return interface_pb2.SearchSpace(nameOfSearchSpace=path, components=searchSpace)

    def getLabel(self, request: interface_pb2.emptyMessage, context=None) -> interface_pb2.Label:
        return interface_pb2.Label(name_of_label=self.evaluator.config['label'].stringval)

    def getOptimizationFunction(self, request: interface_pb2.emptyMessage, context=None) -> interface_pb2.OptimizationFunction:
        return interface_pb2.OptimizationFunction(optimizationFunctions=self.evaluator.config['optimization_functions'].subSet.element)

    def getDatasetInfo(self, emptyMessage: interface_pb2.emptyMessage,  context) -> interface_pb2.DatasetInfo:
        openmlID = interface_pb2.KeyValuePair(key="openml_id", value=str(self.evaluator.config["openml_id"].intValue))
        task_or_dataset = interface_pb2.KeyValuePair(key="task_or_dataset", value=self.evaluator.config["task_or_dataset"].stringval)
        return interface_pb2.DatasetInfo(keyValuePair=[openmlID, task_or_dataset])


if __name__ == "__main__":
    logging.basicConfig()
    parser = argparse.ArgumentParser(description='connects to flask server port')
    parser.add_argument('--flask_server_port', '--fsp', type=str, help='enter flask-server port or use the default port by not using this argument', default='50050')
    parser.add_argument('--start_with_standard_port', '--sp', help='Use the standard_port', action='store_true')
    args = parser.parse_args()
    flask_server_port = args.flask_server_port
    start_with_standard_port = args.start_with_standard_port
    EvaluatorServicer().start_evaluator_servicer(start_with_standard_port=start_with_standard_port, flask_server_port=flask_server_port)
