import logging
import socket

import grpc
from abc import ABC
from concurrent import futures

from db.interface_pb2 import PortSignIn, SuccessReport, emptyMessage, SetUpRequest
from db.interface_pb2_grpc import MetaLearnerServicer, FrontendStub, EvaluatorStub, OptimizerStub
import backend.evaluator.python.searchspace as sp
import db.interface_pb2_grpc as interface_pb2_grpc


class MetaLearnerService(MetaLearnerServicer, ABC):
    """
    Base microservice for meta-learning modules.

    Handles gRPC service registration, connection setup to the evaluator and optimizer,
    and provides the shared infrastructure that WarmStartingService, SearchSpaceReductionService,
    and PerformancePredictorService build upon.
    """

    def __init__(self):
        self.logger = logging.getLogger(self.__class__.__name__)
        self.label: str = None
        self.string_search_space: list[str] = None
        self.search_space_name: str = None
        self.number_of_candidates: int = 1
        self.open_ml_id: int = None
        self.search_space_path = "db/data/sklearn-classification.json"
        self.search_space = None
        self.eval_stub = None
        self.opt_stub = None
        self.components_mode: str = None
        self.number_of_warm_starting_candidates: int = None

    def setUp(self, request: SetUpRequest, context=None) -> SuccessReport:
        try:
            self.string_search_space = request.searchSpace.components
            self.search_space_name = request.searchSpace.nameOfSearchSpace
            self.search_space, _ = sp.getSearchSpace(self.search_space_path)
            self.label = request.label.name_of_label
            self.optimization_functions = request.functions.optimizationFunctions
            self.components_mode = request.components_mode if request.HasField('components_mode') else None
            self.number_of_warm_starting_candidates = (
                request.number_of_warm_starting_candidates
                if request.HasField('number_of_warm_starting_candidates') else None
            )
            self.open_ml_id = next(
                (kv.value for kv in request.datasetinfo.keyValuePair if kv.key == "openml_id"),
                None,
            )

            evaluator_channel = grpc.insecure_channel(f'localhost:{request.evaluatorPort}')
            self.eval_stub = EvaluatorStub(evaluator_channel)
            optimizer_channel = grpc.insecure_channel(f'localhost:{request.optimizerPort}')
            self.opt_stub = OptimizerStub(optimizer_channel)

            try:
                self.eval_stub.getEvaluatorConfig(emptyMessage())
            except Exception as e:
                msg = f"Error connecting to evaluator: {e}"
                self.logger.error(msg)
                if context:
                    context.set_code(grpc.StatusCode.UNAVAILABLE)
                    context.set_details(msg)
                return SuccessReport(success=False, errorDescription=msg)

            return SuccessReport(success=True)

        except Exception as e:
            msg = f"Exception in setUp: {e}"
            self.logger.error(msg)
            if context:
                context.set_code(grpc.StatusCode.UNKNOWN)
                context.set_details(msg)
            return SuccessReport(success=False, errorDescription=msg)

    def get_free_port(self) -> int:
        """Returns a free port number above 50050."""
        port = 0
        while port < 50050:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.bind(('', 0))
            _, port = sock.getsockname()
            sock.close()
        return port

    def register_on_frontend(self, port: int, flask_server_port: int):
        """Registers this meta-learner with the Flask service registry."""
        module_name = self.__class__.__name__
        with grpc.insecure_channel(f"localhost:{flask_server_port}") as channel:
            stub = FrontendStub(channel)
            module_description = PortSignIn(
                moduleName=module_name,
                componentClass=PortSignIn.ComponentClass.METALEARNER,
                modulePort=port,
            )
            return stub.registerComponent(module_description)

    def start_metalearner_servicer(self, flask_server_port):
        """Starts the meta-learner service on a random open port."""
        port = self.get_free_port()
        self.serve(port, flask_server_port)

    def serve(self, port: int, flask_server_port: int):
        """Creates and starts the gRPC server."""
        server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
        interface_pb2_grpc.add_MetaLearnerServicer_to_server(self, server)
        server.add_insecure_port(f"localhost:{port}")
        server.start()
        self.register_on_frontend(port, flask_server_port)
        self.logger.info("Started %s, listening on %s", self.__class__.__name__, port)
        server.wait_for_termination()
