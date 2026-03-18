import grpc
from db.interface_pb2_grpc import ControllerStub
from db.interface_pb2 import PortAddresses


"""
This file is for testing the Controller running on fixed ports.
"""


def controller_service_test() -> None:
    """tests if Controller at port 50053 is serving along with Evaluator(50052) and Optimizer(50051) ports.
    """
    controller_channel = grpc.insecure_channel('localhost:50053')
    controller_stub = ControllerStub(controller_channel)
    ports = PortAddresses(optimizerPort=50051, evaluatorPort=50052)
    run_response = controller_stub.runController(ports)
    print(run_response)


def main():
    controller_service_test()

if __name__ == "__main__":
    main()
