import unittest

from db.interface_pb2 import CandidateRequest, emptyMessage, SetUpRequest
from optimizer.python.datastructures import Repository
from backend.test import random_configurator
from backend.test.instantiate_components import ComponentInstantiation
from backend.test.test_optimizer.test_request_candidates import TestRequestCandidates
from backend.test.test_evaluator.test_other_evaluator_rpcs import TestOtherEvaluatorRPCs
from searchspace_visualisation import searchspace_visualizer


class TestEvaluatorOptimizerInteraction(unittest.TestCase):
    optimizers: []
    evaluators: []

    @classmethod
    def setUpClass(cls):
        cls.evaluators = ComponentInstantiation().get_configured_evaluators()
        cls.optimizers = ComponentInstantiation().get_configured_optimizers()

    def test_request_candidates_with_real_evaluation(self):
        number_of_configurations = 4
        number_of_samples = 3
        number_of_iterations = 3
        request_candidates_tester = TestRequestCandidates()
        evaluator_tester = TestOtherEvaluatorRPCs()
        for evaluator in self.evaluators:
            for optimizer in self.optimizers:
                if optimizer.name == "SmacOptimizer" and evaluator.name == "Java.MultilabelEvaluator":
                    # reconfigure until you find a small enough search space
                    while True:
                        print("new config for multilabel")
                        searchspace = evaluator.getSearchSpace(emptyMessage())
                        repo = Repository.parse_strings(searchspace.components, searchspace.nameOfSearchSpace)
                        label = evaluator.getLabel(emptyMessage())
                        labelrepo = searchspace_visualizer.filter_repo_for_label(repo, label.name_of_label)
                        if len(labelrepo) < 10:
                            break
                        random_configurator.set_random_config(evaluator.getEvaluatorConfig, evaluator.setEvaluatorConfig, evaluator.resetEvaluatorConfig)
                with self.subTest(f"Evaluator: {evaluator.name} and optimizer {optimizer.name}"):
                    for _ in range(0, number_of_configurations):
                        random_configurator.set_random_config(evaluator.getEvaluatorConfig, evaluator.setEvaluatorConfig, evaluator.resetEvaluatorConfig)
                        random_configurator.set_random_config(optimizer.getOptimizerConfig, optimizer.setOptimizerConfig, optimizer.resetOptimizerConfig)
                        print(f"new config, ddebug")
                        search_space = evaluator.getSearchSpace(emptyMessage())
                        repo = Repository.parse_strings(search_space.components, search_space.nameOfSearchSpace)
                        label = evaluator.getLabel(emptyMessage())
                        function = evaluator.getOptimizationFunction(emptyMessage())
                        # integration test -> assumes these all work.
                        request = SetUpRequest(searchSpace=search_space, label=label, functions=function)
                        succes_report = optimizer.setUp(request)
                        self.assertTrue(succes_report.success, msg=f"answer is {succes_report}")
                        candidate_request = CandidateRequest(numberOfCandidates=number_of_samples)
                        candidates = request_candidates_tester.check_get_candidates(optimizer.requestCandidates, candidate_request, label.name_of_label, repo)
                        for _ in range(0, number_of_iterations):
                            with self.subTest():
                                evaluation_report = evaluator_tester.check_evaluation_report(evaluator, candidates)
                                print(f"debug, {evaluation_report}")
                                candidate_request = CandidateRequest(evaluationReport=evaluation_report, numberOfCandidates=number_of_samples)
                                print("yyy")
                                candidates = request_candidates_tester.check_get_candidates(optimizer.requestCandidates, candidate_request, label.name_of_label, repo)



