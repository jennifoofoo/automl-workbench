"""
Module for OptimizationService class.

The OptimizationService is the implementation of a microservice functions.
It is part of the integration with gRPC and extends the OptimizerServicer class.
The service allows for retrieving candidates, configurable parameters and setting new parameters, and starting a controller servicer.

Classes:
    OptimizationService: Main class that acts as a microservice and provides the necessary functions for optimization.

Methods:
    run: This abstract method is to be implemented by a subclass and returns a list of component descriptions.
    requestCandidates: Implements the requestCandidates microservice function which takes a CandidateRequest and returns a list of candidates.
    getOptimizerConfig: This abstract method is to be implemented by a subclass and returns a list of ConfigOptions.
    setOptimizerConfig: This abstract method is to be implemented by a subclass and takes a list of ConfigOptions to set new parameters.
    get_free_port: A helper method that finds an open port in the system greater than 50050.
    start_optimizer_servicer: Starts the controller servicer with a random port greater than 50050.
    register_on_frontend: Registers a controller on the frontend.

Attributes:
    candidate_index (generator): A generator to keep track of unique candidate IDs.
    label (str): The name of the label.
    index_path (pathlib.Path): The path to the search space.
    number_of_candidates (int): The number of candidates requested.
    optimization_function (str): The name of the optimization function.
    feedback (EvaluationReport): The feedback about the previous iteration.

Note:
    To include another optimizer component just add another file and create a class that 
    inherits from the OptimizationService class. Then you have to implement the important 
    method like `run` for the process of the optimization or the set- and getOptimizerConfig
    methods for the communication between the optimizer and the frontend. Further information 
    are provided in the method docstrings.
"""

from abc import ABC, abstractmethod
from pathlib import Path
from concurrent import futures
import socket
import grpc
import db.interface_pb2_grpc as interface_pb2_grpc
from db.interface_pb2 import CandidateRequest, ConfigOptions, SuccessReport, Candidate, Candidates, emptyMessage, \
    EvaluationReport, PortSignIn, ConfigurableParameter, SetUpRequest


class OptimizationService(interface_pb2_grpc.OptimizerServicer, ABC):
    """
    OptimizationService implements a microservice for optimizing candidate solutions. 
    It extends the OptimizerServicer class from the `interface_pb2_grpc` module, which is part of the gRPC integration.

    The class contains methods for handling incoming candidate requests, retrieving the configuration options for the optimizer, 
    and setting the configuration options for the optimizer. The class also contains methods for starting the servicer and registering 
    the servicer on the frontend. 
    """

    def __init__(self) -> None:
        """
        Initialize the OptimizationService class.

        :param candidate_index: A generator that produces unique indices for candidates.
        :type candidate_index: generator
        :param label: A label for the optimization service.
        :type label: str
        :param index_path: The path to the index for the optimization service.
        :type index_path: Path
        :param number_of_candidates: The number of candidates for the optimization service.
        :type number_of_candidates: int
        :param optimization_function: The optimization function for the optimization service.
        :type optimization_function: str
        :param feedback: The evaluation report for the optimization service.
        :type feedback: EvaluationReport
        """
        def _id_counter():
            """
            Generate unique indices for candidates.

            :return: The next unique index for a candidate.
            :rtype: int
            """
            counter = 0
            while True:
                counter += 1
                yield counter

        self.candidate_index = _id_counter()
        self.label: str = None
        self.stringSearchSpace: list[str] = None
        self.searchSpaceName: str = None
        self.number_of_candidates: int = 1
        self.optimization_functions: list[str] = None
        self.feedback: EvaluationReport = None
        super().__init__()

    @abstractmethod
    def run(self) -> list[str]:
        """
        This abstract method must be implemented by subclasses of OptimizationService. 
        It performs the following steps:
        1. Create a repository by reading the searchspace.
        2. Search for components.
        3. Initialize components with parameters.
        4. Create a JSON string from each component instance in the list with comp_inst.json().

        Returns:
            A list of strings representing the component descriptions for the candidates.
        """
        ...

    def setUp(self, request: SetUpRequest, context= None) -> SuccessReport:
        self.stringSearchSpace = request.searchSpace.components
        if not self.stringSearchSpace:
            return SuccessReport(success=False, errorDescription="no components in the search space")
        self.searchSpaceName = request.searchSpace.nameOfSearchSpace
        self.label = request.label.name_of_label
        self.optimization_functions = request.functions.optimizationFunctions
        return SuccessReport(success=True)

    def requestCandidates(self, request: CandidateRequest, context=None) -> Candidates:
        """
        This method implements the microservice function requestCandidates. It must have the same name as the RPC defined in the protobuf file.

        :param request: An instance of the CandidateRequest class which contains information about the number of candidates, label, and optimization function.
        :param context: A parameter used to set the status code for the response.

        :returns: A list of Candidate objects, each of which contains a component description and an ID.

        :raises: An error with a status code of grpc.StatusCode.NOT_FOUND if the number of requested candidates is negative.
        """
        self.number_of_candidates = request.numberOfCandidates
        if request.HasField("evaluationReport"):
            self.feedback = request.evaluationReport
        else:
            self.feedback = None

        # Checks if input is valid.
        if self.number_of_candidates < 0:
            context.abort(grpc.StatusCode.NOT_FOUND,
                          "Can't request negative number of candidates!")

        # Get component description for every Candidate from the subclass Optimizer.
        component_description = self.run()

        # Creates a list of candidates to recommend with the description.
        candidates_to_recommend = [
            Candidate(componentDescription=component_description[j], id=next(
                self.candidate_index))
            for j in range(len(component_description))
        ]
        return Candidates(candidate=candidates_to_recommend)

    @abstractmethod
    def getOptimizerConfig(self, request: emptyMessage = None, context=None) -> ConfigOptions:
        """
        Get the configuration options for the optimizer.

        This abstract method must be implemented by subclasses of `OptimizationService`. 
        It returns the configuration options for the optimizer represented by a `ConfigOptions` object.

        :param request: An empty message.
        :param context: The context for the gRPC call.
        :type request: emptyMessage
        :type context: None
        :return: A list of all the configurable options
        :rtype: ConfigOptions
        """
        ...

    @abstractmethod
    def setOptimizerConfig(self, request: ConfigurableParameter, context=None) -> SuccessReport:
        """
        Gets a `ConfigurableParameter` object that contains the parameter of the
        optimization process that should be changed.

        :param request: A `ConfigurableParameter` object that contains a parameter
        of the optimization process.
        :param context: The context for the gRPC call.
        :return: A positive `SuccessReport` with the updated config options if there was no problem with adapting the new
        parameters values, or a negative `SuccessReport` if not.
        """
        ...

    def resetOptimizerConfig(self, request: emptyMessage, context)->ConfigOptions:
        """
        resets the Config to an empty config
        :param request: emptyMessage
        :param context: contains the context of the grpc call
        :return: The empty config
        """
        """
        :param request: 
        :param context: 
        :return: 
        """
        ...
    def get_free_port(self):
        """
        Retrieve a free port in the system.

        :return: A free port number greater than 50050.
        :rtype: int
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

    def start_optimizer_servicer(self, flask_server_port):
        """
        Starts the controller servicer on a random open port greater than 50050.
        """
        port = self.get_free_port()
        self.serve(port, flask_server_port)

    def register_on_frontend(self, port, flask_server_port):
        """
        Registers the optimizer on the frontend.

        :param port: The port on which the optimizer is running.
        :type port: int
        """
        module_name = self.__class__.__name__
        flask_server_channel = "localhost:" + str(flask_server_port)
        with grpc.insecure_channel(flask_server_channel) as channel:
            stub = interface_pb2_grpc.FrontendStub(channel)
            module_description = PortSignIn(moduleName=module_name,
                                            componentClass=PortSignIn.ComponentClass.OPTIMIZER,
                                            modulePort=port)
            success = stub.registerComponent(module_description)

    def serve(self, port, flask_server_port):
        """
        Creates a gRPC server and starts serving the optimizer servicer.
        :param port: The port number on which the server will be listening.
        """
        server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
        interface_pb2_grpc.add_OptimizerServicer_to_server(self, server)
        server.add_insecure_port("localhost:" + str(port))
        server.start()
        self.register_on_frontend(port, flask_server_port)
        print(
            f"Started {self.__class__.__name__}-Server, listening on {port}...")
        print("please insert this number in line 41 of test_client")
        server.wait_for_termination()
