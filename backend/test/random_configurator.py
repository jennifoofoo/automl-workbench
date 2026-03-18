import logging
import random
import sys
import unittest

from db.interface_pb2 import ConfigurableParameter, emptyMessage, SubSet
from backend.test.test_evaluator import test_sklearn_evaluator
from backend.evaluator.python.sklearn_evaluator.sklearn_evaluator_servicer import EvaluatorServicer

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class ConfigurationException(Exception):
    pass


def set_random_config(get_config, set_config, reset_config):
    configurator = TestComponentConfigurationMethods()
    old_config = get_config(emptyMessage())
    reset_config(emptyMessage())
    config_options = get_config(emptyMessage())
    max_tries = len(config_options.parameters) * 2

    for i in range(0, max_tries):
        new_params = get_config(emptyMessage())
        non_set_parameters = (list(filter(lambda param: param.HasField('nonSetParameter'), new_params.parameters)))
        if non_set_parameters:
            next_param = non_set_parameters[0]
            old_param = next((param for param in old_config.parameters if param.name == next_param.name), None)
            configurator.check_rand_parameter_values(set_config, next_param, old_param)
        else:
            break

    new_params = get_config(emptyMessage())
    non_set_parameters = (list(filter(lambda param: param.HasField('nonSetParameter'), new_params.parameters)))


    if non_set_parameters:
        raise ConfigurationException(f'Was not able to set a config after {max_tries} tries.')


def set_sklearn_evaluator_config(get_config, set_config, reset_config, openml_id = 44096, label = "BasicClassifier"):
    configurator = TestComponentConfigurationMethods()
    config_options = get_config(emptyMessage())

    for param in config_options.parameters:
        if param.name == "task_or_dataset":
            param.stringval = "DATASET"
            answer = set_config(param)
            logging.info(f"config {param.name} set to {param.stringval}")
            
        elif param.name == "target_column ('default' for default)":
            param.stringval = "default"
            answer = set_config(param)
            logging.info(f"config {param.name} set to {param.stringval}")
            
        elif param.name == "train_size":
            param.doubleVal = 0.80
            answer = set_config(param)
            logging.info(f"config {param.name} set to {param.doubleVal}")
            
        elif param.name == 'openml_id':
            param.intValue = openml_id
            answer = set_config(param)
            logging.info(f"config {param.name} set to {param.intValue}")
            
        elif param.name == "label":
            param.stringval = label
            answer = set_config(param)
            logging.info(f"config {param.name} set to {param.stringval}")
            
        elif param.name == "k_fold_crossval (off if value is 1)":
            param.intValue = 1
            answer = set_config(param)
            logging.info(f"config {param.name} set to {param.intValue}")
            
        elif param.name == "classification_or_regression":
            param.stringval = "CLASSIFICATION"
            answer = set_config(param)
            logging.info(f"config {param.name} set to {param.stringval}")
        
        elif param.name == "optimization_functions":
            selected_subset = ["sklearn.metrics.accuracy_score"]
            configurator.check_change_non_numerical_parameter(selected_subset, param, set_config)
            logging.info(f"config {param.name} set to {selected_subset}")

    

# makes the tests, but actual testing is in test_configuration to avoid circular imports.
class TestComponentConfigurationMethods(unittest.TestCase):


    # checks params in general, sets
    def check_set_parameters(self, get_config, set_config, reset_config):
        config_options = get_config(emptyMessage())
        for param in config_options.parameters:
            with self.subTest(f"configuration to be tested: {config_options}, param to be tested {param.name}"):
                self.check_param_syntax(param)
                self.check_border_values_and_changing_values_multiple_times(set_config, param)
                reset_config(emptyMessage())
        max_tries = len(config_options.parameters) * 2
        for i in range(0, max_tries):
            new_params = get_config(emptyMessage())
            non_set_parameters = (list(filter(lambda param: param.HasField('nonSetParameter'), new_params.parameters)))
            if not non_set_parameters:
                break
            next_parameter = random.choice(non_set_parameters)
            self.check_rand_parameter_values(set_config, next_parameter)
        new_params = get_config(emptyMessage())
        non_set_parameters = (list(filter(lambda param: param.HasField('nonSetParameter'), new_params.parameters)))
        if non_set_parameters:
            print(f"[MANUAL CHECK NECESSARY]: did not get a valid config after {max_tries} tries.\n{non_set_parameters} are not set.")

    def check_rand_parameter_values(self, set_config, config_param: ConfigurableParameter, old_param: ConfigurableParameter = None):
        type = config_param.paramType
        if type == ConfigurableParameter.INTEGER:
            max_value = 50
            min_value = -50
            if config_param.HasField('min'):
                min_value = config_param.min.intValue
            if config_param.HasField('max'):
                max_value = config_param.max.intValue
            if min_value != max_value:
                min_value = int(min_value)
                max_value = int(max_value)
                self.assertTrue(min_value < max_value, msg=f"min should be lower or equal to max, min: {max_value} and max {max_value} of config_param {config_param}")
                rand_value = random.randrange(min_value, max_value)
                self.check_set_parameter(config_param, rand_value, set_config)
        elif type == ConfigurableParameter.DOUBLE:
            max_value = sys.float_info.max
            min_value = sys.float_info.min
            if config_param.HasField('min'):
                min_value = config_param.min.doubleValue
            if config_param.HasField('max'):
                max_value = config_param.max.doubleValue
            if min_value != max_value:
                rand_value = random.uniform(min_value, max_value)
                self.check_set_parameter(config_param, rand_value, set_config)
        if type == ConfigurableParameter.SUBSET:
            rand_len = random.randrange(1, len(config_param.catDomain.catValues)-1)
            shuffled_list = config_param.catDomain.catValues
            random.shuffle(shuffled_list)
            random_subset = shuffled_list[:rand_len]
            self.check_set_parameter(config_param, random_subset, set_config)
        if type == ConfigurableParameter.CATEGORICAL:
            possible_values = config_param.catDomain.catValues
            if old_param and old_param.HasField('stringval'):
                if len(possible_values) > 1:
                    possible_values = [value for value in possible_values if value != old_param.stringval]
            random_value = random.choice(possible_values)
            self.check_set_parameter(config_param, random_value, set_config)
        if type == ConfigurableParameter.STRING:
            random_string = "default" # so configuration of sklearn evaluator is easier
            self.check_set_parameter(config_param, random_string, set_config)

    def check_border_values_and_changing_values_multiple_times(self, set_config, config_param: ConfigurableParameter):
        type = config_param.paramType
        if type == ConfigurableParameter.INTEGER:
            max = 50
            min = -50
            if config_param.HasField('min'):
                min = config_param.min.intValue
            if config_param.HasField('max'):
                max = config_param.max.intValue
            self.check_set_parameter(config_param, min, set_config)
            self.check_set_parameter(config_param, max, set_config)
            if min == max:
                print(f"Integer parameter {config_param.name} with min equal to max = {min}\n{config_param}")
        elif type == ConfigurableParameter.DOUBLE:
            max = sys.float_info.max
            min = sys.float_info.min
            if config_param.HasField('min'):
                min = config_param.min.doubleValue
            if config_param.HasField('max'):
                max = config_param.max.doubleValue
            self.check_set_parameter(config_param, min, set_config)
            self.check_set_parameter(config_param, max, set_config)
            if min == max:
                print(f"Double parameter {config_param.name} with min equal to max = {min}")
        elif type == ConfigurableParameter.SUBSET:
            self.check_set_parameter(config_param, [random.choice(config_param.catDomain.catValues)], set_config)
            self.check_set_parameter(config_param, config_param.catDomain.catValues, set_config)
        elif type == ConfigurableParameter.CATEGORICAL:
            pass
        elif type == ConfigurableParameter.STRING:
            self.check_set_parameter(config_param, "this is a random string", set_config)
            self.check_set_parameter(config_param, "value_two", set_config)
        else:
            print(f"unknown parameter type: {type} in \n{config_param}")

    def check_param_syntax(self, config_param: ConfigurableParameter):
        type = config_param.paramType
        msg = f"if param_type = Integer/Double, max value has to be intValue/doublevalue as well - config param: {config_param}"
        if type == ConfigurableParameter.INTEGER:
            if config_param.HasField('max'):
                self.assertTrue(config_param.max.HasField("intValue"), )
            if config_param.HasField('min'):
                self.assertTrue(config_param.min.HasField("intValue"), msg)
        if type == ConfigurableParameter.DOUBLE:
            if config_param.HasField('max'):
                self.assertTrue(config_param.max.HasField("doubleValue"), msg)
            if config_param.HasField('min'):
                self.assertTrue(config_param.min.HasField("doubleValue"), msg)
        if type == ConfigurableParameter.SUBSET:
            self.assertTrue(config_param.HasField("catDomain"), f"subset needs a categorical domain {config_param}")
        if type == ConfigurableParameter.CATEGORICAL:
            self.assertTrue(config_param.HasField("catDomain"), f"categorical configurable parameter needs a categorical domain {config_param}")
        if type == ConfigurableParameter.UPLOAD:
            self.assertTrue(config_param.HasField("acceptedFileTypes"), f"for upload configurable parameters the accepted file types need to be specified. {config_param}")

    def check_set_parameter(self, config_param, value, set_config):
        if config_param.paramType == ConfigurableParameter.INTEGER or config_param.paramType == ConfigurableParameter.DOUBLE:
            self.check_change_numerical_parameter(value, config_param, set_config)
        elif config_param.paramType == ConfigurableParameter.UPLOAD:
            print("upload parameter have to be checked manually")
        else:
            self.check_change_non_numerical_parameter(value, config_param, set_config)

    def _test_set_parameter(self, updated_param, value, set_config):
        decimal_place_precision = 5
        answer = set_config(updated_param)
        if not answer.success:
            print(f"[MANUAL CHECK NECESSARY]: tried to change {updated_param.name} to {value}, but it was not possible")
            print(answer.errorDescription)
        else:
            self.assertTrue(answer.HasField('updatedConfigOptions'),
                            "the updated config needs to be send with the success report when changing a parameter.")
            config_params = answer.updatedConfigOptions.parameters
            answer_param = None
            for param in config_params:
                if param.name == updated_param.name:
                    answer_param = param
                    break
            self.assertTrue(answer_param, f"The changed parameter {updated_param.name} is not part of the new config")
            msg = f"it was not possible to change {updated_param.name} to the value {value}\nreturned parameter: {answer_param}"
            if updated_param.paramType == ConfigurableParameter.DOUBLE:
                self.assertEqual(round(answer_param.doubleVal, decimal_place_precision), round(value, decimal_place_precision), msg)
            elif updated_param.paramType == ConfigurableParameter.INTEGER:
                self.assertEqual(answer_param.intValue, value, msg)
            elif updated_param.paramType == ConfigurableParameter.SUBSET:
                self.assertEqual(answer_param.subSet.element, list(map(str, value)), msg)
            else:
                self.assertEqual(answer_param.stringval, value)

    def check_change_non_numerical_parameter(self, value, config_param, set_config):
        if config_param.paramType == ConfigurableParameter.SUBSET:
            updated_param = ConfigurableParameter(name=config_param.name, paramType=config_param.paramType,
                                                  subSet=SubSet(element=value), catDomain=config_param.catDomain)
        elif config_param.paramType == ConfigurableParameter.CATEGORICAL:
            updated_param = ConfigurableParameter(name=config_param.name, paramType=config_param.paramType,
                                                  stringval=value, catDomain=config_param.catDomain)
        elif config_param.paramType == ConfigurableParameter.STRING:
            updated_param = ConfigurableParameter(name=config_param.name, paramType=config_param.paramType,
                                                  stringval=value)
        else:
            raise Exception("wrong use of the test method")
        self._test_set_parameter(updated_param, value, set_config)

    def check_change_numerical_parameter(self, value, config_param:ConfigurableParameter, set_config):
        if config_param.HasField('min') and config_param.HasField('max'):
            if config_param.paramType == ConfigurableParameter.INTEGER:
                updated_param = ConfigurableParameter(name=config_param.name, max=config_param.max, min = config_param.min,
                                                  intValue=value, paramType=config_param.paramType)
            else:
                updated_param = ConfigurableParameter(name=config_param.name, max=config_param.max, min = config_param.min,
                                                      doubleVal=value, paramType=config_param.paramType)
        elif config_param.HasField('min'):
            if config_param.paramType == ConfigurableParameter.INTEGER:
                updated_param = ConfigurableParameter(name=config_param.name, min=config_param.min,
                                                      intValue=value, paramType=config_param.paramType)
            else:
                updated_param = ConfigurableParameter(name=config_param.name, min=config_param.min,
                                                      doubleVal=value, paramType=config_param.paramType)

        elif config_param.HasField('max'):
            if config_param.paramType == ConfigurableParameter.INTEGER:
                updated_param = ConfigurableParameter(name=config_param.name, max=config_param.max,
                                                      intValue=value, paramType=config_param.paramType)
            else:
                updated_param = ConfigurableParameter(name=config_param.name, max=config_param.max,
                                                      doubleVal=value, paramType=config_param.paramType)
        else:
            if config_param.paramType == ConfigurableParameter.INTEGER:
                updated_param = ConfigurableParameter(name=config_param.name, intValue=value, paramType=config_param.paramType)
            else:
                updated_param = ConfigurableParameter(name=config_param.name, doubleVal=value, paramType=config_param.paramType)
        self._test_set_parameter(updated_param, value, set_config)


    def check_reset_config(self, get_config, set_config, reset_config):
        number_of_tests = 3
        config = get_config(emptyMessage())
        for i in range(0, number_of_tests):
            if len(config.parameters) > 1:
                no_of_params = random.randrange(1, len(config.parameters))
            else:
                no_of_params = 1
            for j in range(0, no_of_params):
                new_params = get_config(emptyMessage()).parameters
                next_parameter = random.choice(new_params)
                self.check_rand_parameter_values(set_config, next_parameter)
            reset_config(emptyMessage(), None)
            new_params = get_config(emptyMessage()).parameters
            set_parameters = list(filter(lambda param: not param.HasField('nonSetParameter'), new_params))
            if set_parameters:
                for new_param in set_parameters:
                    for old_param in config.parameters:
                        if new_param.name == old_param.name:
                            for key in vars(new_param).keys():
                                self.assertEqual(getattr(new_param, key), getattr(old_param, key))

    def check_exception_handling(self, get_config, set_config, reset_config):
        config = get_config(emptyMessage())
        for param in config.parameters:
            with self.subTest(f'checking for parameter {param}'):
                self._exception_for_param(param, set_config)
            reset_config(emptyMessage())
        non_existent_config_param = ConfigurableParameter(name="non-existing-param", paramType=ConfigurableParameter.INTEGER, nonSetParameter=emptyMessage())
        answer = set_config(non_existent_config_param)
        self.assertTrue(not answer.success, "It should not be successful tu set the config using parameter that is not part of the config")
        #if config_param.HasField('min') and config_param.HasField('max'):

    def _exception_for_param(self, config_param: ConfigurableParameter, set_config):
        type = config_param.paramType
        if type == ConfigurableParameter.INTEGER:
            if config_param.HasField('min'):
                value = config_param.min.intValue-1
                config_param.intValue = value
                answer = set_config(config_param)
                self.assertTrue(not answer.success, f"it should not be possible to set {config_param.name} to {value}, \n{answer}")
                updated_config_param = next((param for param in answer.updatedConfigOptions.parameters if param.name == config_param.name))
                if updated_config_param.HasField('intValue'):
                    self.assertTrue(updated_config_param.intValue != value, f"it should not be possible to set {config_param.name} to {value}, \n{answer}")
            if config_param.HasField('max'):
                value = config_param.max.intValue+1
                config_param.intValue = value
                answer = set_config(config_param)
                self.assertTrue(not answer.success, f"it should not be possible to set {config_param.name} to {value}, \n{answer}")
                updated_config_param = next((param for param in answer.updatedConfigOptions.parameters if param.name == config_param.name))
                self.assertTrue(updated_config_param.intValue != value, f"it should not be possible to set {config_param.name} to {value}, \n{answer}")
        elif type == ConfigurableParameter.DOUBLE:
            if config_param.HasField('min'):
                value = config_param.min.doubleValue-1
                config_param.doubleVal = value
                answer = set_config(config_param)
                self.assertTrue(not answer.success, f"it should not be possible to set {config_param.name} to {value}, \n{answer}")
                updated_config_param = next((param for param in answer.updatedConfigOptions.parameters if param.name == config_param.name))
                self.assertTrue(updated_config_param.doubleVal != value, f"it should not be possible to set {config_param.name} to {value}, \n{answer}")
            if config_param.HasField('max'):
                value = config_param.max.doubleValue+1
                config_param.doubleVal = value
                answer = set_config(config_param)
                self.assertTrue(not answer.success, f"it should not be possible to set {config_param.name} to {value}, \n{answer}")
                updated_config_param = next((param for param in answer.updatedConfigOptions.parameters if param.name == config_param.name))
                self.assertTrue(updated_config_param.doubleVal != value, f"it should not be possible to set {config_param.name} to {value}, \n{answer}")
        elif type == ConfigurableParameter.SUBSET:
            value = SubSet(element=["not_possible_element"])
            updated_param = ConfigurableParameter(name=config_param.name, paramType=config_param.paramType,
                                                  subSet=value, catDomain=config_param.catDomain)
            answer = set_config(updated_param)
            self.assertTrue(not answer.success, f"it should not be possible to set {config_param.name} to {value}, \n{answer}")
            updated_config_param = next((param for param in answer.updatedConfigOptions.parameters if param.name == config_param.name))
            self.assertTrue(updated_config_param.subSet != value, f"it should not be possible to set {config_param.name} to {value}, \n{answer}")
        elif type == ConfigurableParameter.CATEGORICAL:
            value = "not_possible_element"
            config_param.stringval = value
            answer = set_config(config_param)
            self.assertTrue(not answer.success, f"it should not be possible to set {config_param.name} to {value}, \n{answer}")
            updated_config_param = next((param for param in answer.updatedConfigOptions.parameters if param.name == config_param.name))
            self.assertTrue(updated_config_param.stringval != value, f"it should not be possible to set {config_param.name} to {value}, \n{answer}")
        elif type == ConfigurableParameter.STRING:
            pass
        else:
            print(f"unknown parameter type: {type} in \n{config_param}")

    def test_sklearn_setup(self):
        evaluator = EvaluatorServicer()
        set_random_sklearn_evaluator_config(get_config=evaluator.getEvaluatorConfig, set_config=evaluator.setEvaluatorConfig, reset_config=evaluator.resetEvaluatorConfig)
        config_options = evaluator.getEvaluatorConfig(emptyMessage())
        for param in config_options.parameters:
            if param.name == 'openml_id':
                self.assertEqual(44096, param.intValue)

            if param.name == "task_or_dataset":
                self.assertEqual("DATASET", param.stringval)

            if param.name == "label":
                self.assertEqual("BasicClassifier", param.stringval)
        for key_value_pair in evaluator.getDatasetInfo(emptyMessage=emptyMessage(), context=None).keyValuePair:
            print(key_value_pair)


