import os
import unittest
from backend.evaluator.python.sklearn_evaluator import evaluator
import backend.evaluator.python.sklearn_evaluator.dataencapsulation as dataencapsulation
from db.interface_pb2 import ConfigurableParameter, CategoricalDomain, \
    ConfigOptions, \
    Candidates, Candidate, NumericalValue


path_file = os.path.dirname(os.path.realpath(__file__))
root_path = path_file+"/../../"

def construct_candidates_object():
    candidates = Candidates()
    with open(root_path+'backend/evaluator/python/sklearn_evaluator/test/XGBoost.json', 'r') as file:
        candidate1_componentDescr = file.read()
    candidate1 = Candidate(componentDescription=candidate1_componentDescr, shareOfTrainingInstances=0.7, id=1)
    with open(root_path+'backend/evaluator/python/sklearn_evaluator/test/prototype.json', 'r') as file:
        candidate2_componentDescr = file.read()
    candidate2 = Candidate(componentDescription=candidate2_componentDescr, shareOfTrainingInstances=0.7, id=2)
    candidates.candidate.extend([candidate1, candidate2])
    return candidates

@unittest.skip("not updated yet")
class TestEvaluator(unittest.TestCase):

    # @classmethod
    # def setUpClass(cls):
    #     cls.

    def setUp(self):
        self.evaler = evaluator.Evaluator()

    def test_setOptimizationFunctions(self):
        # first set datastore to a classification problem
        configList = ConfigOptions()
        configList.parameters.extend(
            [
                ConfigurableParameter(name="train_size",
                                      doubleVal=0.5,
                                      min=NumericalValue(doubleValue=0.1),
                                      max=NumericalValue(doubleValue=0.9)
                                      ),
                ConfigurableParameter(name="openml_id",
                                      intValue=37,
                                      min=NumericalValue(intValue=1),
                                      max=NumericalValue(intValue=99999999),
                                      catDomain=CategoricalDomain(catValues=["DATASET", "default-target", "CLASSIFICATION"])
                                      ),
            ]
        )
        for config_param in configList.parameters:
            self.evaler.setEvaluatorConfig(config_param)
        configList.parameters.extend(
            [
                ConfigurableParameter(name="optimization_functions", catDomain=CategoricalDomain(catValues=["sklearn.metrics.f1_score", "sklearn.metrics.precision_score", "nonsense"]))
            ]
        )
        for config_param in configList.parameters:
            (_success, _err) = self.evaler.setEvaluatorConfig(config_param)
            self.assertTrue(_err != "")
        self.assertEqual(len(self.evaler.config["optimization_functions"].optFun.optimizationFunctions), 2)
        self.assertEqual(self.evaler.config["optimization_functions"].optFun.optimizationFunctions[0], "sklearn.metrics.f1_score")
        self.assertEqual(self.evaler.config["optimization_functions"].optFun.optimizationFunctions[1], "sklearn.metrics.precision_score")


    def test_setEvaluatorConfig(self):
        configList = ConfigOptions()
        configList.parameters.extend(
            [
                ConfigurableParameter(name="train_size",
                                      doubleVal=0.5,
                                      min=NumericalValue(doubleValue=0.1),
                                      max=NumericalValue(doubleValue=0.9)
                                      ),
                ConfigurableParameter(name="openml_id",
                                      intValue=31, #credit-g
                                      min=NumericalValue(intValue=1),
                                      max=NumericalValue(intValue=99999999),
                                      catDomain=CategoricalDomain(catValues=["DATASET", "checking_status", "CLASSIFICATION"])
                                      ),
            ]
        )
        for config_param in configList.parameters:
            (_success, _err) = self.evaler.setEvaluatorConfig(config_param)
            print(_err)
            self.assertEqual(True, _success)
            self.assertEqual("", _err, "Error message from setting new config: %s" % _err)
        self.assertEqual(self.evaler.data.id, 31, "Data in dataholder object wasn't updated")
        self.assertEqual(self.evaler.config['openml_id'].intValue, 31, "Evaluator-Configuration of openml_id wasn't updated")
        self.assertEqual(self.evaler.config['openml_id'].catDomain.catValues[1].stringValue, "checking_status", "Wrong target column selected")

    def test_setRegressionModel(self):
        openml_id = 217
        configList = ConfigOptions(parameters=[
            ConfigurableParameter(name="openml_id",
                                  intValue=openml_id,
                                  min=NumericalValue(intValue=1),
                                  max=NumericalValue(intValue=99999999)
                                  )
        ])
        (_success, _err) = self.evaler.setEvaluatorConfig(configList.parameters[0])
        self.assertEqual(True, _success, "Error message from setting new config: %s" % _err)
        self.assertEqual(self.evaler.config['openml_id'].intValue, openml_id, "OpenML id not updated in Evaluator")
        self.assertEqual(self.evaler.data.id, openml_id, "Data not updated in Data object")
        self.assertEqual(self.evaler.data.target_feature, dataencapsulation.TargetFeature.REGRESSION, "target_feature "
                                                                                                      "incorrect in "
                                                                                                      "dataholder")
        self.assertEqual(self.evaler.config['openml_id'].catDomain.catValues[2].stringValue, "REGRESSION", "target_feature incorrect in \
                                                                                            Evaluator.config")

    def test_evaluateCandidates(self):
        candidates = construct_candidates_object()
        evaluation_report = self.evaler.evaluateCandidates(candidates)
        self.assertEqual(len(evaluation_report.report), 2)

    def test_setConfig_k_crossfold(self):
        config_list = [ConfigurableParameter(name="train_size",
                                             doubleVal=0.8, min=NumericalValue(doubleValue=0.1), max=NumericalValue(doubleValue=0.9)),
                       ConfigurableParameter(name="openml_id",
                                             intValue=31, min=NumericalValue(intValue=1),
                                             catDomain=CategoricalDomain(catValues=["data_input", "target_column", "target_feature"])),
                       ConfigurableParameter(name="optimization_functions", catDomain=CategoricalDomain(catValues=["sklearn.metrics.accuracy_score"]))
                       ]
        eval = evaluator.Evaluator()
        for config_param in config_list:
            _success, _err = eval.setEvaluatorConfig(config_param)
            self.assertEqual(_success, True)
            self.assertEqual(_err, "")
        self.assertEqual(eval.config["openml_id"].catDomain.catValues[3].stringValue, "10")
        self.assertEqual(eval.data.cross_val, 10)
        configList = ConfigOptions()
        configList.parameters.extend(
            [
                ConfigurableParameter(name="openml_id",
                                      intValue=217,
                                      min=NumericalValue(intValue=1),
                                      max=NumericalValue(intValue=99999999),
                                      catDomain=CategoricalDomain(catValues=["DATASET",
                                                                             "default-target",
                                                                             "REGRESSION"
                                                                             ])
                                      )
            ]
        )
        for config_param in config_list:
            eval.setEvaluatorConfig(config_param)
        self.assertEqual(eval.config["openml_id"].catDomain.catValues[3].stringValue, "1")
        self.assertEqual(eval.data.cross_val, 1)
        self.assertEqual(eval.data.id, 217, "Data not updated in Data object")
        self.assertEqual(eval.data.target_feature, dataencapsulation.TargetFeature.REGRESSION, "target_feature "
                                                                                                      "incorrect in "
                                                                                                      "dataholder")
        self.assertEqual(eval.config['openml_id'].catDomain.catValues[2].stringValue, "REGRESSION", "target_feature incorrect in \
                                                                                            Evaluator.config")


if __name__ == "__main__":
    unittest.main()