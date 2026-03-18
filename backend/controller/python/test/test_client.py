import grpc
from db.interface_pb2_grpc import ControllerStub, FrontendStub
from db.interface_pb2 import emptyMessage, PortAddresses
from google.protobuf.json_format import MessageToDict

"""
This file is for testing the Controller grpc services (runController, getControllerConfig, setControllerConfig) during development
This file can be deleted or refactored as soon as Frontend is able to call these services
"""


optimizerPort = 0
evaluatorPort = 0
controllerPort = 0

def get_and_set_all_ports() -> None:
    """Creates a stub for Frontend and collects all the ports for microservices into a dict.
    """    
    with grpc.insecure_channel("localhost:50050") as channel:
        stub = FrontendStub(channel)
        response = stub.sendPorts(emptyMessage())
        components_and_ports = MessageToDict(response)
        allPorts = []
        for component in components_and_ports:
            for each in components_and_ports[component]:
                allPorts.append(each["port"])
                print(each)
        global evaluatorPort
        evaluatorPort = allPorts[0]
        print("evaluator port:" + str(evaluatorPort))
        global optimizerPort
        optimizerPort = allPorts[1]
        print("optimizer port:" + str(optimizerPort))
        global controllerPort
        controllerPort = allPorts[2]
        print("controller port:" + str(controllerPort))


def controller_service_test()-> None:
    """Tests if Controller at the generated port is serving
    """
    controller_channel = grpc.insecure_channel('localhost:' + str(controllerPort))
    controller_stub = ControllerStub(controller_channel)
    ports = PortAddresses(optimizerPort=int(optimizerPort), evaluatorPort=int(evaluatorPort))
    print(ports)
    run_response = controller_stub.runController(ports)
    print(run_response)


def main() -> None:
    get_and_set_all_ports()
    controller_service_test()

if __name__ == "__main__":
    main()
