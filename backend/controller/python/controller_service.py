import time
import traceback
from concurrent import futures
from abc import ABC, abstractmethod
from db.interface_pb2_grpc import OptimizerStub, EvaluatorStub, FrontendStub, MetaLearnerStub, ControllerServicer, add_ControllerServicer_to_server
from db.interface_pb2 import CandidateRequest, ConfigOptions, SuccessReport, Candidates, EvaluationReport, emptyMessage, \
    PortAddresses, PortSignIn, SetUpRequest
from db.interface_pb2_grpc import OptimizerStub, EvaluatorStub, FrontendStub, ControllerServicer, add_ControllerServicer_to_server
from db.interface_pb2 import CandidateRequest, ConfigOptions, SuccessReport, Candidates, EvaluationReport, emptyMessage, \
    \
    PortAddresses, PortSignIn, SetUpRequest, SetUpRequest
import socket, logging
import grpc


class ControllerResponseError(Exception):
    def __init__(self, message):
        self.message = message

    def __str__(self):
        return self.message

"""
The parent-class of all controllers.
Sets up stubs for components(Optimizers and Evaluator). Sends request on an Optimizer to get Candidates, 
that it sends to Evaluator to get Feedback(optionally).
Registers Controllers on Frontend with dynamically assigned ports. 

"""


class ControllerService (ControllerServicer, ABC):

    def __init__(self):
        self.opt_stub = None
        self.eva_stub = None
        self.meta_stub = None

    def optimizer_setup(self, optimizer_port) -> None:
        """ Set Up for an optimizer: creates optimizer stub.
        
        Args:
           int for the port address            
        """
        optimizer_channel = grpc.insecure_channel('localhost:' + str(optimizer_port))
        self.opt_stub = OptimizerStub(optimizer_channel)

    def evaluator_setup(self, evaluator_port) -> None:
        """ Set Up for an evaluator: creates evaluator stub

        Args:
           int for the port address
        """
        evaluator_channel = grpc.insecure_channel('localhost:' + str(evaluator_port))
        self.eva_stub = EvaluatorStub(evaluator_channel)

    def metalearner_setup(self, metalearner_port) -> None:
        """ Set Up for an meta learner: creates metalearner stub

        Args:
           int for the port address
        """
        metalearner_channel = grpc.insecure_channel('localhost:' + str(metalearner_port))
        self.meta_stub = MetaLearnerStub(metalearner_channel)

    def receive_candidates(self, number_of_Candidates, feedback: EvaluationReport = None) -> Candidates:
        """ Sends a request to the Optimizer and receives
            a list of Candidates based on that request.

        Args:
           number_of_Candidates: int for the number of Candidates that are to be requested,
           feedback: optional EvaluationReport
           warmstarting_candidates: optional Candidates for warmstarting

        Returns:
            Response from optimizer (Candidates).
        """

        if feedback is not None:
            request_for_candidates = CandidateRequest(
                numberOfCandidates=number_of_Candidates,
                evaluationReport=feedback
            )
        else:
            try:
                searchSpace=self.eva_stub.getSearchSpace(emptyMessage())
                label=self.eva_stub.getLabel(emptyMessage())
                functions=self.eva_stub.getOptimizationFunction(emptyMessage())
                set_up_answer = self.opt_stub.setUp(SetUpRequest(searchSpace=searchSpace, label=label, functions=functions))
                if not set_up_answer.success:
                    raise ControllerResponseError(f"The set up of the optimizer was not successful: {set_up_answer.errorDescription}")
            except Exception as e:
                raise ControllerResponseError(f"The set up of the optimizer was not successful: {e}")
            request_for_candidates = CandidateRequest(numberOfCandidates=number_of_Candidates, evaluationReport=None)
        try:
            optimizer_response = self.opt_stub.requestCandidates(request_for_candidates)
            if not optimizer_response:
                raise ControllerResponseError(f"requesting the candidates was not successful: {optimizer_response}")
        except Exception as e:
            raise ControllerResponseError(f"requesting the candidates was not successful: {e}")

        return optimizer_response


    def receive_evaluations(self, candidates) -> EvaluationReport:
        """Sends a list of candidates to the evaluator and receives feedback

        Args:
            candidates: List of candidates

        Returns:
            Feedback from Evaluator
        """
        try:
            evaluator_response = self.eva_stub.evaluateCandidates(candidates)
        except Exception as e:
            raise ControllerResponseError(f"the evaluator had a problem while evaluating the candidates: {e}")
        return evaluator_response
    
    def receive_warmstarting_candidates(self, numberOfCandidates) -> Candidates:
        """Sends a candidate request to the warm starting meta learner and receives warm starting candidates

        Args:
            candidate_request: CandidateRequest

        Returns:
            Candidates for warmstarting

        """
        searchSpace=self.eva_stub.getSearchSpace(emptyMessage())
        label=self.eva_stub.getLabel(emptyMessage())
        self.meta_stub.setUp(SetUpRequest(searchSpace=searchSpace, label=label))

        candidate_request = CandidateRequest(numberOfCandidates=numberOfCandidates)

        try:
            warmstarter_response = self.meta_stub.getWarmstartingCandidates(candidate_request)
        except Exception as e:
            logging.error(traceback.format_exc())
            
        return warmstarter_response


    def setUpController(self, ports: PortAddresses) -> None:
        """Sets up the Optimizer and Evaluator with their respective port address

        Args:
           a message containing the numbers of whichever ports
           the optimizer and evaluator services are listening to
        """
        self.evaluator_setup(ports.evaluatorPort)
        self.optimizer_setup(ports.optimizerPort)
        self.metalearner_setup(ports.metalearnerPort)

    def runController(self, request: PortAddresses, context=None) -> EvaluationReport:
        """Calls a method to set up the evaluator and optimizer stubs and starts a run.

        Args:
           a message containing the numbers of whichever ports
           the optimizer and evaluator services are listening to

        Returns:
           A report containing all evaluations that took place during the run
        """
        self.setUpController(request)
        try:
            report = self.run(run_id=time.time())
            print("report in service")
            print(report)
            return report
        except ControllerResponseError as err:
            logging.error(traceback.format_exc())
            return SuccessReport(success=False, errorDescription=err.message)


    @abstractmethod
    def run(cls, run_id: float) -> EvaluationReport:
        """ Runs Controller"""        
        ...

    @abstractmethod
    def getControllerConfig(self, request: emptyMessage, context=None) -> ConfigOptions:
        """Gets config of a controller as grpc-Object.
        Returns:
            ConfigOptions: config in form of grpc. 
            The content of the config is saved in "parameters"-value
        """   
        ...

    @abstractmethod
    def setControllerConfig(self, request: ConfigOptions, context=None) -> SuccessReport:
        """Sets config parameters in grpc object.
        Returns:
            Success Report
        """   
        ...


    @abstractmethod
    def resetControllerConfig(self, request, context=None) -> ConfigOptions:
        """Resets the config to an empty config.
        Returns:
            ConfigOption
        """
        ...
        
    def get_free_port(self) -> int:
        """Starts a socket connection to grab a free port
        
        Returns: 
            An open port in the system > 50050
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
        
        
    def start_controller_servicer(self, flask_server_port) -> None:
        """Starts the controller servicer with random port > 50050
        """
        port = self.get_free_port()
        self.serve(port, flask_server_port)

    def register_on_frontend(self, port, flask_server_port) -> None:
        """Registers a controller on the frontend
        Args: 
            port: The port on which controller is running
            flask_server_port: The port on which flask_server is running
        """
        module_name = self.__class__.__name__
        with grpc.insecure_channel("localhost:" + flask_server_port) as channel:
            stub = FrontendStub(channel)
            module_description = PortSignIn(moduleName=module_name, 
                                                        componentClass=PortSignIn.ComponentClass.CONTROLLER,
                                                        modulePort=port)
            success = stub.registerComponent(module_description)

    def serve(self, port, flask_server_port)-> None:
            """Creating gRPC Port and serves on it.
            Args: 
                port: The port on which controller is running
                flask_server_port: The port on which flask_server is running
            """            
            server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
            add_ControllerServicer_to_server(self, server)
            server.add_insecure_port("localhost:" + str(port))
            server.start()
        
            self.register_on_frontend(port, flask_server_port)
            
            print("Listening at: " + str(port))
            server.wait_for_termination()
