import db.interface_pb2_grpc as interface_pb2_grpc
import grpc
import db.interface_pb2 as interface_pb2
from backend.evaluator.python.amltk.amltk_evaluator import AmltkEvaluator
from backend.evaluator.python.evaluator_service import EvaluatorService
import backend.evaluator.python.searchspace as ss
import argparse


class AmltkServicer(interface_pb2_grpc.EvaluatorServicer, EvaluatorService):
    def __init__(self):
        super().__init__(AmltkEvaluator)
        self.searchSpacePath = ""

    def evaluateCandidates(self, candidates: interface_pb2.Candidates, context=None) -> interface_pb2.EvaluationReport:
        if len(candidates.candidate) == 0:
            context.abort(grpc.StatusCode.INVALID_ARGUMENT, "List of Candidates is empty")
        return self.evaluator.evaluateCandidates(candidates)

    def getEvaluatorConfig(self, emptyMessage: interface_pb2.emptyMessage, context=None) -> interface_pb2.ConfigOptions:
        configOptions = interface_pb2.ConfigOptions()
        for key in self.evaluator.config:
            configOptions.parameters.append(self.evaluator.config[key])
        return configOptions

    def setEvaluatorConfig(self, request: interface_pb2.ConfigurableParameter, context=None) -> interface_pb2.SuccessReport:
        (_success, _err) = self.evaluator.setEvaluatorConfig(request)
        print('_________________________________________________________________________')
        print('Neue Evaluator Konfiguration:\n')
        print(self.evaluator.config)
        configOptions = interface_pb2.ConfigOptions()
        for key in self.evaluator.config:
            configOptions.parameters.append(self.evaluator.config[key])
        return interface_pb2.SuccessReport(success=_success, errorDescription=_err, updatedConfigOptions=configOptions)

    def resetEvaluatorConfig(self, request: interface_pb2.emptyMessage, context=None) -> interface_pb2.ConfigOptions:
        self.evaluator = AmltkEvaluator
        configOptions = interface_pb2.ConfigOptions()
        for key in self.evaluator.config:
            configOptions.parameters.append(self.evaluator.config[key])
        return configOptions

    def getSearchSpace(self, emptyMessage: interface_pb2.emptyMessage, context=None) -> interface_pb2.SearchSpace:
        return interface_pb2.SearchSpace(searchSpace=ss.getSearchSpace(self.searchSpacePath), nameOfSearchSpace=self.searchSpacePath)


parser = argparse.ArgumentParser(description='connects to flask server port')
parser.add_argument('--flask_server_port', '--fsp', type=str, help='enter flask-server port or use the default port by not using this argument', default='50050')
parser.add_argument('--start_with_standard_port', '--sp', help='Use the standard_port', action='store_true')
args = parser.parse_args()
flask_server_port = args.flask_server_port
start_with_standard_port = args.start_with_standard_port

if __name__ == "__main__":
    AmltkServicer().start_evaluator_servicer(start_with_standard_port=start_with_standard_port, flask_server_port=flask_server_port)
