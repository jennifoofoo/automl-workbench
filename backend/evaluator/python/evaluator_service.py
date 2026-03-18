import db.interface_pb2_grpc as interface_pb2_grpc
import db.interface_pb2 as interface_pb2
from abc import ABC, abstractmethod
import socket
import grpc
from concurrent import futures


class EvaluatorService(interface_pb2_grpc.EvaluatorServicer, ABC):
    def __init__(self, evaluator):
        self.evaluator = evaluator

    @abstractmethod
    def evaluateCandidates(self, candidates: interface_pb2.Candidates, context=None) -> interface_pb2.EvaluationReport:
        """
        This method implements the microservice function evaluateCandidates.
        :param candidates: Description of candidates that the evaluator has to evaluate
        :param context: A parameter used to set the status code for the response.
        :return: evaluation of the candidates
        """

    @abstractmethod
    def getEvaluatorConfig(self, emptyMessage: interface_pb2.emptyMessage, context=None) -> interface_pb2.ConfigOptions:
        """
        This method returns the current config of the selected evaluator.
        :param emptyMessage: empty message (can be ignored)
        :param context: parameter used to set the status code for the response
        :return: current config
        """

    @abstractmethod
    def setEvaluatorConfig(self, request: interface_pb2.ConfigurableParameter, context=None) -> interface_pb2.SuccessReport:
        """
        This method sets a parameter of the config to the value of the argument it receives and returns the updated config
        :param request: A 'Configurable Parameter' object that should be used to update the corresponding parameter in the config
        :param context: parameter used to set the status code for the response
        :return: A success report and the updated config if the setting of the parameter was successful. Otherwise the
        success report should contain a description of the error
        """

    @abstractmethod
    def resetEvaluatorConfig(self, request: interface_pb2.emptyMessage, context=None) -> interface_pb2.ConfigOptions:
        """
        This methods sets the config of the evaluator back to its default (empty config)
        :param request: empty Message (can be ignored)
        :param context: parameter used to set the status code for the response
        :return: empty config
        """

    @abstractmethod
    def getSearchSpace(self, request: interface_pb2.emptyMessage, context=None) -> interface_pb2.SearchSpace:
        """
        This Method returns the Searchspace, that should be used by the optimizer
        :param request: empty message (can be ignored)
        :param context: parameter used to set the status code for the reponse
        :return: path to the searchspace (located inside this project)
        """

    @abstractmethod
    def getLabel(self, request: interface_pb2.emptyMessage, context=None) -> interface_pb2.Label:
        """
        This Method returns the Label that should be used for optimization
        :param request: empty message (can be ignored)
        :param context: parameter used to set the status code for the response
        :return: label for optimization
        """

    @abstractmethod
    def getOptimizationFunction(self, request, context=None) -> interface_pb2.OptimizationFunction:
        """
        This Method returns the scores/functions that should be minimized in the optimization
        :param request: empty message (can be ignored)
        :param context: parameter used to set the status code for the response
        :return: list of the relevant functions
        """

    def get_free_port(self):
        """
        Starts a socket connection to grab a free port
        :return: An open port in the system > 50050
        """
        port = 0
        while port < 50050:
            try:
                sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                sock.bind(('', 0))
                _, port = sock.getsockname()
                sock.close()
                port = port
            except OSError:
                port = port
        return port

    def register_on_frontend(self, port, flask_server_port):
        """
        Registers the evaluator on the frontend
        :param port: The port on which the evaluator is running
        """
        module_name = self.__class__.__name__
        with grpc.insecure_channel("localhost:" + flask_server_port) as channel:
            stub = interface_pb2_grpc.FrontendStub(channel)
            module_description = interface_pb2.PortSignIn(moduleName=module_name, componentClass=interface_pb2.PortSignIn.ComponentClass.EVALUATOR, modulePort=int(port))
            success = stub.registerComponent(module_description)
            print(success)

    def serve(self, port):
        server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
        interface_pb2_grpc.add_EvaluatorServicer_to_server(self, server)
        server.add_insecure_port('[::]:'+port)
        server.start()
        print(f"Started {self.__class__.__name__}-Server, listening on {port}...")
        server.wait_for_termination()

    def start_evaluator_servicer(self, start_with_standard_port, flask_server_port):
        """
        Starts the evaluator servicer with random port > 50050
        """
        if start_with_standard_port:
            port = '50052'
        else:
            port = str(self.get_free_port())
        self.register_on_frontend(port, flask_server_port)
        self.serve(port)
