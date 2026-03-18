import threading
import time

import grpc

import db.interface_pb2 as interface_pb2
from evaluator.python.evaluator_service import EvaluatorService
from db.interface_pb2 import ConfigurableParameter, emptyMessage, SetUpRequest, SuccessReport
from db.interface_pb2_grpc import EvaluatorStub
from optimizer.python.optimization_service import OptimizationService
from test.instantiate_components import ComponentInstantiation

class MockException(Exception):
    pass

class CallReport:

    called_method: str
    args: list[dict[str, any]]

    def __init__(self, called_method_name, arguments:list[any]):
        self.called_method = called_method_name
        self.args = []
        for argument in arguments:
            dict = {}
            for field, value in argument.ListFields():
                dict[field.name] = value
            self.args.append(dict)

    def __str__(self):
        return f"method {self.called_method} was called with arguments: {self.args}"


class MockEvaluatorServicer(EvaluatorService):
    call_reports: list[CallReport]
    in_exception_throw_mode = False
    def __init__(self):
        super().__init__(MockEvaluator())
        #key has to be the same as the parametername
        self.config = {
            "name" : ConfigurableParameter(name="name", paramType=ConfigurableParameter.STRING, nonSetParameter=emptyMessage())
        }
        self.call_reports = []

    def evaluateCandidates(self, candidates: interface_pb2.Candidates, context=None) -> interface_pb2.EvaluationReport:
        self.call_reports.append(CallReport('evaluateCandidates', [candidates]))
        if self.in_exception_throw_mode:
            raise MockException("this is a test Exception.")
        reports = []
        for candidate in candidates.candidate:
            function = interface_pb2.Function(name="function", result=0.3)
            report = interface_pb2.EvaluationData(candidate=candidate, id=2, evaluationStatus=interface_pb2.EvaluationData.SUCCESSFUL,
                                                  function=[function])
            reports.append(report)
        report = interface_pb2.EvaluationReport(report=reports)
        return report

    def getEvaluatorConfig(self, request: emptyMessage = None, context=None) -> interface_pb2.ConfigOptions:
        configOptions = interface_pb2.ConfigOptions()
        for key in self.config:
            configOptions.parameters.append(self.config[key])
        return configOptions

    def setEvaluatorConfig(self, request: ConfigurableParameter, context=None) -> interface_pb2.SuccessReport:
        self.config[request.name] = request
        return interface_pb2.SuccessReport(success=True, updatedConfigOptions=self.getEvaluatorConfig())

    def resetEvaluatorConfig(self, request: emptyMessage, context=None) -> interface_pb2.ConfigOptions:
        self.config = {
            "name" : ConfigurableParameter(name="name", paramType=ConfigurableParameter.STRING, nonSetParameter=emptyMessage())
        }
        return self.getEvaluatorConfig()

    def getSearchSpace(self, request: interface_pb2.emptyMessage, context=None) -> interface_pb2.SearchSpace:
        if self.in_exception_throw_mode:
            raise MockException("this is a test Exception.")
        self.call_reports.append(CallReport('getSearchSpace', [request]))
        return interface_pb2.SearchSpace(nameOfSearchSpace="name", components=['{component: has_a_name}'])

    def getOptimizationFunction(self, request, context = None) -> interface_pb2.OptimizationFunction:
        if self.in_exception_throw_mode:
            raise MockException("this is a test Exception.")
        self.call_reports.append(CallReport('getOptimizationFunction', [request]))
        return interface_pb2.OptimizationFunction(optimizationFunctions=['function'])

    def getLabel(self, request: interface_pb2.emptyMessage, context = None) -> interface_pb2.Label:
        if self.in_exception_throw_mode:
            raise MockException("this is a test Exception.")
        self.call_reports.append(CallReport('getLabel', [request]))
        return interface_pb2.Label(name_of_label="label")

    def new_test(self):
        self.call_reports = []
        self.in_exception_throw_mode = False


class MockEvaluator():
    def __init__(self):
        super().__init__()
        #key has to be the same as the parametername
        self.name = "mockevaluator"


class MockOptimizer(OptimizationService):
    call_reports: list[CallReport]
    in_exception_throw_mode = False
    in_unsuccessful_mode = False

    def __init__(self):
        super().__init__()
        #key has to be the same as the parametername
        self.config = {
            "name" : ConfigurableParameter(name="name", paramType=ConfigurableParameter.STRING, nonSetParameter=emptyMessage())
        }
        self.call_reports = []

    def start_optimizer_servicer(self, flask_server_port):
        port = self.get_free_port()
        self.serve(port, flask_server_port)


    def run(self) -> interface_pb2.Candidates:
        cand = interface_pb2.Candidate(componentDescription="desc", shareOfTrainingInstances=0.7, id=3)
        if self.in_unsuccessful_mode:
            return interface_pb2.Candidates(candidate=[])
        return interface_pb2.Candidates(candidate=[cand])

    def setUp(self, request: SetUpRequest, context= None) -> SuccessReport:
        if self.in_exception_throw_mode:
            raise MockException("this is a test Exception.")
        self.call_reports.append(CallReport('setUp', [request]))
        if self.in_unsuccessful_mode:
            return interface_pb2.SuccessReport(success=False)
        return interface_pb2.SuccessReport(success=True)

    def requestCandidates(self, request: interface_pb2.CandidateRequest, context=None) -> interface_pb2.Candidates:
        if self.in_exception_throw_mode:
            raise MockException("this is a test Exception.")
        self.call_reports.append(CallReport('requestCandidates', [request]))
        cand = interface_pb2.Candidate(componentDescription="desc", shareOfTrainingInstances=0.7, id=3)
        if self.in_unsuccessful_mode:
            return interface_pb2.Candidates(candidate=[])
        return interface_pb2.Candidates(candidate=[cand])

    def new_test(self):
        self.call_reports = []
        self.in_exception_throw_mode = False
        self.in_unsuccessful_mode = False

    def getOptimizerConfig(self, request: emptyMessage = None, context=None) -> interface_pb2.ConfigOptions:
        configOptions = interface_pb2.ConfigOptions()
        for key in self.config:
            configOptions.parameters.append(self.config[key])
        return configOptions

    def setOptimizerConfig(self, request: ConfigurableParameter, context=None) -> interface_pb2.SuccessReport:
        self.config[request.name] = request
        print("new configuration")
        return interface_pb2.SuccessReport(success=True, updatedConfigOptions=self.getOptimizerConfig())

    def resetOptimizerConfig(self, request: emptyMessage, context=None) -> interface_pb2.ConfigOptions:
        self.config = {
            "name" : ConfigurableParameter(name="name", paramType=ConfigurableParameter.STRING, nonSetParameter=emptyMessage())
        }
        return self.getOptimizerConfig()


class MockObjectHandler():
    mock_evaluator_tupel = None
    mock_optimizer_tupel = None
    #singleton.

    def __init__(self, flask_server_port):
        self.flask_server_port = flask_server_port

    def start_mock_optimizer(self):
        if self.mock_optimizer_tupel:
            return self.mock_optimizer_tupel
        mock_optimizer = MockOptimizer()
        eva_thread = threading.Thread(target=mock_optimizer.start_optimizer_servicer, args=(self.flask_server_port,))
        eva_thread.daemon = True
        eva_thread.start()
        time.sleep(2)
        port = None
        if not ComponentInstantiation().components_and_ports:
            raise Exception("[IMPORTANT] You need to start the flask server in order for the tests with mock objects to work.")
        for optimizer in ComponentInstantiation().components_and_ports.optimizers:
            if optimizer.componentName == 'MockOptimizer':
                port = optimizer.port
                break
        self.mock_optimizer_tupel = (mock_optimizer, port)
        return self.mock_optimizer_tupel

    def start_mock_evaluator(self):
        if self.mock_evaluator_tupel:
            return self.mock_evaluator_tupel
        mock_evaluator = MockEvaluatorServicer()
        opt_thread = threading.Thread(target=mock_evaluator.start_evaluator_servicer, args=(False, self.flask_server_port,))
        opt_thread.daemon = True
        opt_thread.start()
        time.sleep(2)
        port = None
        for evaluator in ComponentInstantiation().components_and_ports.evaluators:
            if evaluator.componentName == 'MockEvaluatorServicer':
                port = evaluator.port
                break
        if not port:
            raise Exception("something went wrong at the implementation, the MockEvaluatorServicer is not registered at flask server.")
        self.mock_evaluator_tupel = (mock_evaluator, port)
        return self.mock_evaluator_tupel


    def test_mock(self):
        ev, port = self.start_mock_evaluator()
        evaluator_channel = grpc.insecure_channel('localhost:' + str(port))
        eva_stub = EvaluatorStub(evaluator_channel)
        searchspace2 = eva_stub.getSearchSpace(emptyMessage())
        print(searchspace2)

