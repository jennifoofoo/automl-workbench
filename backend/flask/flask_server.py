import logging
import argparse

import grpc
from concurrent import futures
from db.interface_pb2_grpc import FrontendServicer, add_FrontendServicer_to_server
from db.interface_pb2 import SuccessReport, PortSignIn, emptyMessage, PortLists, PortNameSet

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class FrontendService(FrontendServicer):
    """gRPC service registry — components register their ports on startup."""
    evaluators = {}
    controllers = {}
    optimizers = {}
    metalearners = {}

    def serve(self, port) -> None:
        server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
        add_FrontendServicer_to_server(self, server)
        server.add_insecure_port("localhost:" + port)
        server.start()
        logger.info("Flask server listening on port %s", port)
        server.wait_for_termination()

    def registerComponent(self, request: PortSignIn, context):
        component_type = request.componentClass
        port = request.modulePort
        module_name = request.moduleName
        logger.info("Registering component: %s (port %s)", module_name, port)

        registry = {
            PortSignIn.ComponentClass.EVALUATOR: self.evaluators,
            PortSignIn.ComponentClass.CONTROLLER: self.controllers,
            PortSignIn.ComponentClass.OPTIMIZER: self.optimizers,
            PortSignIn.ComponentClass.METALEARNER: self.metalearners,
        }
        target = registry.get(component_type)
        if target is not None:
            target[module_name] = port
        else:
            logger.warning("Unknown component type for %s", module_name)

        return SuccessReport(success=True)

    def sendPorts(self, request: emptyMessage, context) -> PortLists:
        def to_list(d):
            return [PortNameSet(componentName=k, port=v) for k, v in d.items()]

        return PortLists(
            evaluators=to_list(self.evaluators),
            optimizers=to_list(self.optimizers),
            controllers=to_list(self.controllers),
            metalearners=to_list(self.metalearners),
        )


def main():
    parser = argparse.ArgumentParser(description='Flask gRPC service registry')
    parser.add_argument('--port', '--p', type=str, default='50050')
    args = parser.parse_args()
    FrontendService().serve(port=args.port)


if __name__ == "__main__":
    main()
