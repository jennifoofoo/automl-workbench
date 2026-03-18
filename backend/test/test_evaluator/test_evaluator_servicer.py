import unittest
import sys
import os
import grpc
from db.interface_pb2_grpc import EvaluatorStub
from db.interface_pb2 import ConfigOptions, Candidates, emptyMessage, ConfigurableParameter, \
    CategoricalDomain, OptimizationFunction, NumericalValue
import db.interface_pb2 as pb2
import db.interface_pb2_grpc as pb2_grpc
from google.protobuf.json_format import MessageToDict


def mockCandidate():
    candidates = Candidates()
    with open(os.path.join('backend/test/prototype.json'), 'r') as file:
        _componentDescription = file.read()
    candidates.candidate.add(componentDescription=_componentDescription, shareOfTrainingInstances = 0.5)
    return candidates

def get_python_sklearn_evaluator():
    with grpc.insecure_channel("localhost:50050") as channel:
        stub = pb2_grpc.FrontendStub(channel)
        message = pb2.emptyMessage()
        response = stub.sendPorts(message)
        componentsAndPorts = MessageToDict(response)
        evaluatorlist = componentsAndPorts["evaluators"]
        print(evaluatorlist)
        evaluator_dict = {}
        for component in evaluatorlist:
            evaluator_dict[component['componentName']] = component['port']
        return evaluator_dict



class TestEvaluatorServicer(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        evaluator_dict = get_python_sklearn_evaluator()
        cls._channel = grpc.insecure_channel('localhost:'+str(evaluator_dict["EvaluatorServicer"]))
        cls._stub = EvaluatorStub(cls._channel)

    def setUp(self):
        self.candidates = mockCandidate()
    
    def test_trainAndValidateFunctionWithMockCandidate(self):
        candidates = mockCandidate()
        evalReport = self._stub.evaluateCandidates(candidates)
        print(evalReport.report[0].function)
        print(evalReport)
        self.assertGreaterEqual(len(evalReport.report), 1, "Evaluation Report has no single EvaluationData object")
    
    def test_MessagePassing(self):
        evaluatorConfigOptions = self._stub.getEvaluatorConfig(emptyMessage())
        print(evaluatorConfigOptions)
        self.assertIsInstance(evaluatorConfigOptions, ConfigOptions)

    def test_setEvaluatorConfig(self):
        configopt = ConfigOptions()
        configOptions = {
            # train size in train-test split
            "train_size": ConfigurableParameter(name="train_size",
                                                doubleVal=0.2,
                                                min=NumericalValue(doubleValue=0.1),
                                                max=NumericalValue(doubleValue=0.9)),
            "openml_id": ConfigurableParameter(name="openml_id",
                                               intValue=2295, min=NumericalValue(intValue=1),
                                               catDomain=CategoricalDomain(catValues=[
                                                   "data_input",
                                                   "target_column",
                                                   "target_feature",
                                                   "k_fold_crossval"
                                               ])),
            "optimization_functions": ConfigurableParameter(name="optimization_functions", optFun=OptimizationFunction(optimizationFunctions=["sklearn.metrics.r2_score"]))
        }
        for key in configOptions:
            configopt.parameters.append(configOptions[key])
        report = self._stub.setEvaluatorConfig(configopt)
        self.assertEqual(report.errorDescription, "")
        self.assertTrue(report.success)

    @classmethod
    def tearDownClass(cls):
        cls._channel.close()


if __name__ == "__main__":
    # cwd = os.getcwd()  # Get the current working directory (cwd)
    # files = os.listdir(cwd)  # Get all the files in that directory
    # print("Files in %r: %s" % (cwd, files))
    print("Be sure to start the Server on a different terminal window first!")
    unittest.main()
