import unittest

from backend.evaluator.python.sklearn_evaluator import sklearn_evaluator_servicer
from db.interface_pb2 import emptyMessage
import backend.test.random_configurator as random_configurator


def setup_sklearn_evaluator(set_config, config_options):
    open_ml_id = (
        next((config_option for config_option in config_options.parameters if config_option.name == 'openml_id'), None))
    if not open_ml_id:
        return
    open_ml_id.intValue = 3
    success = set_config(open_ml_id)
    if success.success:
        config_options = success.updatedConfigOptions
    else:
        print(f"[WARNING]: was not able to set open ml id to four in the evaluator config {success}")

    target_column = next((config_option for config_option in config_options.parameters
                          if config_option.name == "target_column ('default' for default)"), None)
    if not target_column:
        return
    target_column.stringval = 'default'
    success = set_config(target_column)
    if success.success:
        config_options = success.updatedConfigOptions
    else:
        print(f"[WARNING]: was not able to set target column to default in the evaluator config {success}")

class TestSklearnEvaluator(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.evaluator = sklearn_evaluator_servicer.EvaluatorServicer()


    def test_nonsense_openml_id(self):
        random_configurator.set_random_config(self.evaluator.getEvaluatorConfig, self.evaluator.setEvaluatorConfig, self.evaluator.resetEvaluatorConfig)
        config_options = self.evaluator.getEvaluatorConfig(emptyMessage())

        open_ml_id = next((config_option for config_option in config_options.parameters if config_option.name == 'openml_id'), None)
        self.assertTrue(open_ml_id, "no parameter named openml_id")
        open_ml_id.intValue = 9999
        success = self.evaluator.setEvaluatorConfig(open_ml_id)
        self.assertTrue(not success.success, f"The openml-id 9999 does not exist, this should not have been successfull {success}")
        config_options = success.updatedConfigOptions
        updated_open_ml_id = next((config_option for config_option in config_options.parameters if config_option.name == 'openml_id'), None)
        self.assertTrue(updated_open_ml_id.intValue != 9999, f"The openml-id 9999 does not exist, this should not have been successfull {success}")

        updated_open_ml_id.intValue = 2
        config_options = self.evaluator.setEvaluatorConfig(updated_open_ml_id).updatedConfigOptions

        target_column = next((config_option for config_option in config_options.parameters if config_option.name == "target_column ('default' for default)"), None)
        target_column.stringval = "baum"
        success = self.evaluator.setEvaluatorConfig(target_column)
        self.assertTrue(not success.success, f"the target column baum does not exist, this should not have been successfull {success}")
        config_options = success.updatedConfigOptions
        updated_target_column = next((config_option for config_option in config_options.parameters if config_option.name == "target_column ('default' for default)"), None)
        self.assertTrue(updated_target_column.stringval != "baum", f"the target column baum does not exist, this should not have been successfull {success}")




