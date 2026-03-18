import unittest
import time
from db.interface_pb2 import Candidate, Candidates, EvaluationData, EvaluationReport, Function, ConfigurableParameter, \
    NumericalValue
from backend.controller.python.hyperband_controller.hyperband_controller import HyperbandController


class TestHyperbandController(unittest.TestCase):
    #tests for the basic functions are covered in test_controller_service_py


    def setUp(self):
        self.controller = HyperbandController()

    def test_initHyperband(self):
        self.controller.config = [
            ConfigurableParameter(name="Total Number of Training instances", intValue=81, min=NumericalValue(intValue=1)),
            ConfigurableParameter(name="Eta (controls the proportion of configurations discarded in each round)", intValue=2, min=NumericalValue(intValue=1),)
        ]
        max_resources_per_single_config, Eta, total_resources, evaluator_response, max_iterations = self.controller.initHyperband()

        self.assertEqual(max_resources_per_single_config, 81)
        self.assertEqual(Eta, 2)
        self.assertEqual(total_resources, 567)
        self.assertIsNone(evaluator_response)
        self.assertEqual(max_iterations, [6, 5, 4, 3, 2, 1, 0])

    def test_calculate_n_r(self):
        max_resources_per_single_config = 81
        Eta = 2
        iteration = 6
        n, r = self.controller.calculate_n_r(total_resources=567, max_resources_per_single_config=max_resources_per_single_config, Eta=Eta, iteration=iteration)

        self.assertEqual(n, 64)
        self.assertEqual(r, 1.265625)

    def test_calculate_ri_k(self):
        n = 64
        r = 1.265625
        Eta = 2
        bracket = 1
        ri, k = self.controller.calculate_ri_k(n, r, Eta, bracket)
        self.assertEqual(ri, 2.53125)
        self.assertEqual(k, 16)

    def test_calculate_top_k_candidates(self):
        evaluator_response = EvaluationReport(
        report=[
            EvaluationData(candidate=Candidate(componentDescription="test1", shareOfTrainingInstances= 3, id= 1), function=[Function(name="accuracy.score",result=8.0),Function(name="",result=1.0), Function(name="",result=1.0)], id=1),
            EvaluationData(candidate=Candidate(componentDescription="test3", shareOfTrainingInstances= 6, id= 2), function=[Function(name="accuracy.score",result=50.0),Function(name="",result=1.0), Function(name="",result=1.0)], id=2),
            EvaluationData(candidate=Candidate(componentDescription="test3", shareOfTrainingInstances= 6, id= 3), function=[Function(name="accuracy.score",result=4.0), Function(name="",result=1.0), Function(name="",result=1.0)],  id=3),
            EvaluationData(candidate=Candidate(componentDescription="test3", shareOfTrainingInstances= 6, id= 4), function=[Function(name="accuracy.score",result=57.0), Function(name="",result=1.2), Function(name="",result=1.0)],  id=4)
        ])
        k = 2
        response = self.controller.calculate_top_k_candidates(evaluator_response, k)
        self.assertIsInstance(response, Candidates)
        self.assertEqual(len(response.candidate), 2)
        self.assertEqual(response.candidate[0].id, 4)
        self.assertEqual(response.candidate[1].id, 2)

    def test_request_missing_candidates(self):
        evaluator_response = EvaluationReport(
        report=[
            EvaluationData(candidate=Candidate(componentDescription="test1", shareOfTrainingInstances= 3, id= 1), function=[Function(name="accuracy.score",result=8.0),Function(name="",result=1.0), Function(name="",result=1.0)], id=2),
            EvaluationData(candidate=Candidate(componentDescription="test3", shareOfTrainingInstances= 6, id= 3), function=[Function(name="accuracy.score",result=50.0),Function(name="",result=1.0), Function(name="",result=1.0)], id=4),
            EvaluationData(candidate=Candidate(componentDescription="test3", shareOfTrainingInstances= 6, id= 3), function=[Function(name="accuracy.score",result=4.0), Function(name="",result=1.0), Function(name="",result=1.0)],  id=5),
            EvaluationData(candidate=Candidate(componentDescription="test3", shareOfTrainingInstances= 6, id= 3), function=[Function(name="accuracy.score",result=57.0), Function(name="",result=1.2), Function(name="",result=1.0)],  id=6)
        ])
        target_length = 3
        ri = 100
        max_resources_per_single_config = 100
        run_id = time.time()
        response = self.controller.request_missing_candidates(evaluator_response, target_length, ri, max_resources_per_single_config, run_id)
        self.assertIsInstance(response, EvaluationReport)
        self.assertEqual(len(response.report), 4)


if __name__ == '__main__':
    unittest.main()
