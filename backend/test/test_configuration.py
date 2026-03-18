import unittest

from backend.test.instantiate_components import ComponentInstantiation
from backend.test.random_configurator import TestComponentConfigurationMethods

controller = 'controller'
optimizer = 'optimizer'
evaluator = 'evaluator'

class TestConfiguration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.evaluators = ComponentInstantiation().evaluators
        cls.controllers = ComponentInstantiation().controllers
        cls.optimizers = ComponentInstantiation().optimizers


    def test_configurations(self):
        for component in self.optimizers:
            with self.subTest(f"general test of config of {component.name}"):
                self.configuration_test(component, optimizer)
        for component in self.controllers:
            with self.subTest(f"general test of config of {component.name}"):
                self.configuration_test(component, controller)
        for component in self.evaluators:
            with self.subTest(f"general test of config of {component.name}"):
                self.configuration_test(component, evaluator)

    def configuration_test(self, component, type):
        print("[INFO] please note that file upload and the contraints have to be checked manually.")
        if type == optimizer:
            get_config = component.getOptimizerConfig
            set_config = component.setOptimizerConfig
            reset_config = component.resetOptimizerConfig
        elif type == evaluator:
            get_config =  component.getEvaluatorConfig
            set_config = component.setEvaluatorConfig
            reset_config = component.resetEvaluatorConfig
        elif type == controller:
            get_config = component.getControllerConfig
            set_config = component.setControllerConfig
            reset_config = component.resetControllerConfig
        else:
            raise Exception("not one of the recognized services, please add before trying to test.")
        with self.subTest(f"Testing set_parameters for {component.name}"):
            TestComponentConfigurationMethods().check_set_parameters(get_config, set_config, reset_config)
        with self.subTest(f"Testing reset parameters for {component.name}"):
            TestComponentConfigurationMethods().check_reset_config(get_config, set_config, reset_config)
        with self.subTest(f"Testing exception handling for {component.name}"):
            TestComponentConfigurationMethods().check_exception_handling(get_config, set_config, reset_config)


