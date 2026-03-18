import logging
import grpc
from grpc._channel import _InactiveRpcError

from backend.controller.python.basic_controller.basic_controller import BasicController
from backend.controller.python.hyperband_controller.hyperband_controller import HyperbandController
from backend.controller.python.meta_learner_controller.meta_learner_controller import MetaLearnerController
from backend.meta_learner.performance_predictor.basic_performance_predictor import BasicPerformancePredictor
from backend.meta_learner.search_space_reduction.basic_search_space_reducer import BasicSearchSpaceReducer
from backend.meta_learner.warm_starter.basic_warm_starter import BasicWarmStarter
from backend.evaluator.python.sklearn_evaluator import sklearn_evaluator_servicer
from db.interface_pb2 import emptyMessage
from db.interface_pb2_grpc import FrontendStub, ControllerStub, OptimizerStub, EvaluatorStub, MetaLearnerStub
from backend.optimizer.python.random_optimizer.random_optimizer import RandomOptimizer
from backend.optimizer.python.smac_optimizer.smac_optimizer import SmacOptimizer
from backend.test import random_configurator
from backend.test.random_configurator import ConfigurationException

for_coverage_test = True
# should function as a kind of Singleton.
class ComponentInstantiation:
    # should have started the components with standard port 50050.
    flask_server_port = '50050'
    _instance = None
    optimizers = []
    evaluators = []
    controllers = []
    metalearners = []
    components_and_ports = None

    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
    logger = logging.getLogger(__name__)

    @classmethod
    def setUpClass(cls):
        cls.optimizers = []
        cls.evaluators = []
        cls.controllers = []
        if for_coverage_test:
            cls.optimizers, cls.evaluators, cls.controllers, cls.metalearners = get_python_components()
            print("test")
            print("test2")
            try:
                with grpc.insecure_channel("localhost:" + cls.flask_server_port) as channel:
                    stub = FrontendStub(channel)
                    cls.components_and_ports = stub.sendPorts(emptyMessage())
                    print(cls.components_and_ports)

            except _InactiveRpcError:
                print("[WARNING] the mock objects are not able to connect without the flask server")

        else:
            try:
                print(cls.metalearners)
                with grpc.insecure_channel("localhost:" + cls.flask_server_port) as channel:
                    stub = FrontendStub(channel)
                    components_and_ports = stub.sendPorts(emptyMessage())
                    cls.components_and_ports = components_and_ports
                    #components_and_ports = MessageToDict(ports) #returns portlists
                    for controller_port in components_and_ports.controllers:
                        channel = grpc.insecure_channel('localhost:'+str(controller_port.port))
                        control_stub = ControllerStub(channel)
                        control_stub.name = controller_port.componentName
                        cls.controllers.append(control_stub)
                    for optimizer_port in components_and_ports.optimizers:
                        channel = grpc.insecure_channel('localhost:'+str(optimizer_port.port))
                        opt_stub = OptimizerStub(channel)
                        opt_stub.name = optimizer_port.componentName
                        cls.optimizers.append(opt_stub)
                    for evaluator_port in components_and_ports.evaluators:
                        channel = grpc.insecure_channel('localhost:'+str(evaluator_port.port))
                        eva_stub = EvaluatorStub(channel)
                        eva_stub.name = evaluator_port.componentName
                        cls.evaluators.append(eva_stub)
                    for metalearner_port in components_and_ports.metalearners:
                        print("metalearner_port")
                        print(metalearner_port)
                        channel = grpc.insecure_channel('localhost:'+str(metalearner_port.port))
                        meta_stub= MetaLearnerStub(channel)
                        meta_stub.name = metalearner_port.componentName
                        cls.metalearners.append(meta_stub)

            except _InactiveRpcError:
                print("[WARNING]: The test skript is not started, so only python components are tested."
                            "Please start the start.sh skript in testing mode (start.sh test) to test with grpc and java components..")

    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super(ComponentInstantiation, cls).__new__(cls, *args, **kwargs)
        cls._instance.setUpClass()
        return cls._instance

    def get_configured_optimizers(self):
        for optimizer in self.optimizers:
            try:
                random_configurator.set_random_config(optimizer.getOptimizerConfig,
                                                                   optimizer.setOptimizerConfig, optimizer.resetOptimizerConfig)
            except ConfigurationException:
                print(f"[CAUTION] was not able to get a running configuration for optimizer {optimizer.name}, if tests for this one fail it might be because of that.")
        return self.optimizers

    def get_configured_evaluators(self):
        for evaluator in self.evaluators:
            try:
                random_configurator.set_random_config(evaluator.getEvaluatorConfig,
                                                                   evaluator.setEvaluatorConfig, evaluator.resetEvaluatorConfig)
            except ConfigurationException:
                print(f"[CAUTION] was not able to get a running configuration for Evaluator {evaluator.name}, if tests for this one fail it might be because of that.")
        return self.evaluators

    def get_configured_controllers(self):
        for controller in self.controllers:
            try:
                random_configurator.set_random_config(controller.getControllerConfig,
                                                                   controller.setControllerConfig, controller.resetControllerConfig)
            except ConfigurationException:
                print(f"[CAUTION] was not able to get a running configuration for controller {controller.name}, if tests for this one fail it might be because of that.")
        return self.controllers
    
    def get_metalearners(self):
        return self.metalearners

    def get_port_for(self, name_of_component):
        for component_port_tuple in self.components_and_ports:
            if component_port_tuple.componentName == name_of_component:
                return component_port_tuple.port

def get_python_components():
    optimizers = []
    evaluators = []
    controllers = []
    metalearners = []
    smac = SmacOptimizer()
    smac.name = "SmacOptimizer"
    optimizers.append(smac)
    rand_opt = RandomOptimizer()
    rand_opt.name = "RandomOptimizer"
    optimizers.append(rand_opt)
    sk_eval = sklearn_evaluator_servicer.EvaluatorServicer()
    sk_eval.name = "EvaluatorServicer"
    evaluators.append(sk_eval)
    base_contr = BasicController()
    base_contr.name = "BasicController"
    controllers.append(base_contr)
    hyper_contr = HyperbandController()
    hyper_contr.name = "HyperbandController"
    controllers.append(hyper_contr)
    metalearner_controller = MetaLearnerController()
    metalearner_controller.name = "MetaLearnerController"
    controllers.append(metalearner_controller)
    warmstarter = BasicWarmStarter()
    warmstarter.name = "WarmStarter"
    metalearners.append(warmstarter)
    performance_pred = BasicPerformancePredictor()
    performance_pred.name = "PerformancePredictor"
    metalearners.append(performance_pred)
    searchspace_reducer = BasicSearchSpaceReducer()
    searchspace_reducer.name = "SearchSpaceReducer"
    metalearners.append(searchspace_reducer)
    return optimizers, evaluators, controllers, metalearners

