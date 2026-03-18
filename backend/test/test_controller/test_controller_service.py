import grpc
from copy import deepcopy
from db.interface_pb2 import emptyMessage, PortAddresses, CandidateRequest, ConfigurableParameter, Label, \
    OptimizationFunction, NumericalValue, SearchSpace
from db.interface_pb2_grpc import ControllerStub, OptimizerStub, FrontendStub
from google.protobuf.json_format import MessageToDict


TEST_CONFIG = [
    ConfigurableParameter(name="number_of_candidates",
                          intValue=1, min=NumericalValue(intValue=1)),
    ConfigurableParameter(name="number_of_iterations",
                          intValue=2, min=NumericalValue(intValue=1)),
    ConfigurableParameter(name="share_of_training_instances",
                          doubleVal=0.5, min=NumericalValue(doubleValue=0.0),
                          max=NumericalValue(doubleValue=1.0))
]
optimizerPort = 0
evaluatorPort = 0
controllerPort = 0

controller_channel = grpc.insecure_channel('localhost:' + str(controllerPort))
controller_stub = ControllerStub(controller_channel)
ports = PortAddresses(optimizerPort=optimizerPort, evaluatorPort=evaluatorPort)


#gets ports from flask server
#curently only BasicController, RandomOptimizer, and the Evaluator are supported as no other tests are written
#if more components need to work contact Felix Motzet

def test_get_and_set_three_ports():
    """Gets ports from flask server. 
    (For BasicController, RandomOptimizer, and the Evaluator)
    """    
    with grpc.insecure_channel("localhost:50050") as channel:
        stub = FrontendStub(channel)
        response = stub.sendPorts(emptyMessage())
        components_and_ports = MessageToDict(response)
        threePorts = []
        for component in components_and_ports:
            for each in components_and_ports[component]:
                threePorts.append(each["port"])
        global evaluatorPort
        evaluatorPort = threePorts[0]
        global optimizerPort
        optimizerPort = threePorts[1]
        global controllerPort
        controllerPort = threePorts[2]
        #rewrite the ports
        global controller_channel
        controller_channel = grpc.insecure_channel('localhost:' + str(controllerPort))
        global controller_stub
        controller_stub = ControllerStub(controller_channel)
        global ports
        ports = PortAddresses(optimizerPort=optimizerPort, evaluatorPort=evaluatorPort)

def test_config() -> None:
    """Test the config values reassignment
    """    
    old_config = controller_stub.getControllerConfig(emptyMessage())

    new_config = deepcopy(old_config)
    new_config.parameters[0].intValue += 1

    controller_stub.setControllerConfig(new_config)
    new_config_output = controller_stub.getControllerConfig(emptyMessage())
    # num_of_cand = TEST_CONFIG[0].intValue

    assert(new_config != old_config)
    assert(new_config == new_config_output)
    assert (TEST_CONFIG[0].intValue != 2)
    assert (TEST_CONFIG[1].intValue != 0)
    assert (TEST_CONFIG[2].intValue != 0.7)
    print("SUCCESS on test_config")

def test_dummy_candidate():
    """Creating a dummy optimizer stub and recieveng a candidate list from it.
    Checking if its not empty and if its the same amount of candidates as requested.
    """

    dummy_config = [ConfigurableParameter(name="number_of_candidates", intValue=2, min=NumericalValue(intValue=1))]
    dummy_label = Label(name_of_label="MLPipeline")
    dummy_searchspace = SearchSpace(nameOfSearchSpace="dummy searchspace", components=['component', 'component2'])
    dummy_function = OptimizationFunction(optimizationFunctions=["sklearn.metrics.accuracy_score"])
    optimizer_channel = grpc.insecure_channel('localhost:' + str(optimizerPort))
    optimizer_stub = OptimizerStub(optimizer_channel)

    candidate_request = CandidateRequest(numberOfCandidates=dummy_config[0].intValue, label=dummy_label, searchSpace=dummy_searchspace, functions=dummy_function)
    optimizer_response = optimizer_stub.requestCandidates(candidate_request)
    candidate_list = optimizer_response.candidate

    # check if the candidate list is not empty
    assert candidate_list != None
    # check if the candidate list is the same size as the value of requested candidates
    assert len(candidate_list) == candidate_request.numberOfCandidates
    # check if the candidate list is the same size as the value in the config
    assert len(candidate_list) == dummy_config[0].intValue
    print("SUCCESS on test_dummy_candidate")

if __name__ == "__main__":
    test_get_and_set_three_ports()
    print("Just shortly before the execution of commented methods")
    test_config()
    test_dummy_candidate()
