import unittest

from db.interface_pb2 import PortAddresses
from backend.test import random_configurator
from backend.test.instantiate_components import ComponentInstantiation


class TestRun(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.evaluators = ComponentInstantiation().get_configured_evaluators()
        cls.optimizers = ComponentInstantiation().get_configured_optimizers()
        cls.controllers = ComponentInstantiation().get_configured_controllers()

    @unittest.skip("not done yet")
    def test_run(self):
        number_of_configurations = 4
        for controller in self.controllers:
            for evaluator in self.evaluators:
                for optimizer in self.optimizers:
                    for _ in range(0, number_of_configurations):
                        random_configurator.set_random_config(controller.getControllerConfig, controller.setControllerConfig, controller.resetControllerConfig)
                        random_configurator.set_random_config(evaluator.getEvaluatorConfig, evaluator.setEvaluatorConfig, evaluator.resetEvaluatorConfig)
                        random_configurator.set_random_config(optimizer.getOptimizerConfig, optimizer.setOptimizerConfig, optimizer.resetOptimizerConfig)
                        with self.subTest(f"testing run with optimizer {optimizer.name}, evaluator {evaluator} and controller {controller}"):
                            port_addr = PortAddresses(optimizerPort=ComponentInstantiation().get_port_for(optimizer.name)
                                                      , evaluatorPort=ComponentInstantiation().get_port_for(evaluator.name))
                            reply = controller.runController(port_addr)
                            self.assertTrue(reply, msg="there was no reply for run controller")
                            self.assertTrue(reply.success)
                            # if the others actually report their ... errors this should be enough.

