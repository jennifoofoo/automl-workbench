import random
import unittest

from db.interface_pb2 import emptyMessage, EvaluationData, CandidateRequest, SetUpRequest
from optimizer.python.datastructures import Repository
from optimizer.python.random_optimizer.random_optimizer import RandomOptimizer
from backend.test import random_configurator
from backend.test.instantiate_components import ComponentInstantiation

smaller_tests = False
number_of_configurations = 3 if smaller_tests else 8

#   requires RandomOptimizer to work correctly
class TestOtherEvaluatorRPCs(unittest.TestCase):
    evaluators: []

    @classmethod
    def setUpClass(cls):
        cls.evaluators = ComponentInstantiation().get_configured_evaluators()
    def test_label_in_repo_labels(self):
        for evaluator in self.evaluators:
            for _ in range(0, number_of_configurations-1):
                random_configurator.set_random_config(evaluator.getEvaluatorConfig, evaluator.setEvaluatorConfig, evaluator.resetEvaluatorConfig)
                with self.subTest(f"evaluator is {evaluator.name}"):
                    searchspace = evaluator.getSearchSpace(emptyMessage())
                    repo = Repository.parse_strings(searchspace.components, searchspace.nameOfSearchSpace)
                    label = evaluator.getLabel(emptyMessage())
                    name = label.name_of_label
                    self.assertIn(name, repo.get_all_labels(), "[MANUAL CHECK] Label is not a label of the given repository")

    def test_opt_fun_and_candidate_in_report(self):
        for evaluator in self.evaluators:
            for _ in range(0, number_of_configurations-1):
                random_configurator.set_random_config(evaluator.getEvaluatorConfig, evaluator.setEvaluatorConfig, evaluator.resetEvaluatorConfig)
                with self.subTest(f"evaluator is {evaluator.name}"):
                    request = get_candidate_descs(evaluator)
                    self.check_evaluation_report(evaluator, request)

    def check_evaluation_report(self, evaluator, request):
        evaluation_report = evaluator.evaluateCandidates(request)
        reports = evaluation_report.report
        opt_funs = evaluator.getOptimizationFunction(emptyMessage()).optimizationFunctions
        for report in reports:
            functions = report.function
            if report.status == EvaluationData.SUCCESSFUL:
                for opt_fun in opt_funs:
                    self.assertIn(opt_fun, [func.name for func in functions],
                                  f"The optimization function {opt_fun} should be in the evaluation report {reports}")
        for candidate in request.candidate:
            self.assertIn(candidate.id, [report.candidate.id for report in reports],
                          f"the candidate {candidate.componentDescription} was given to the evaluator but does not appear in evaluation report {reports}")
        if not any([report for report in reports if report.status  == EvaluationData.SUCCESSFUL]):
            print(f"[MANUAL CHECK NECESSARY]: no evaluation was successfull for candidates {request.candidate}"
                  f"\nThe Evaluation report: {reports}")
        print(f"Report of evaluator {evaluator.name} tested.")
        return evaluation_report

    def test_with_false_candidate_desc_handling(self):
        for evaluator in self.evaluators:
            with self.subTest(f"testing with json but wrong desc for evaluator {evaluator.name}"):
                random_configurator.set_random_config(evaluator.getEvaluatorConfig, evaluator.setEvaluatorConfig, evaluator.resetEvaluatorConfig)
                candidates = get_wrong_candidate_desc(evaluator)
                self._check_reports_crashed(candidates, evaluator)

            with self.subTest(f"testing with non json desc for evaluator {evaluator.name}"):
                candidates = get_wrong_candidate_desc(evaluator)
                for candidate in candidates.candidate:
                    candidate.componentDescription = "non_sense_string"
                candidates.runId = random.randrange(0, 40)
                self._check_reports_crashed(candidates, evaluator)

            with self.subTest(f"testing with empty string desc for evaluator {evaluator.name}"):
                candidates = get_wrong_candidate_desc(evaluator)
                for candidate in candidates.candidate:
                    candidate.componentDescription = ""
                candidates.runId = random.randrange(0, 40)
                self._check_reports_crashed(candidates, evaluator)

            with self.subTest(f"testing with nonsense shares of training instances for evaluator {evaluator.name}"):
                candidates = get_candidate_descs(evaluator)
                for candidate in candidates.candidate:
                    candidate.shareOfTrainingInstances = -0.2
                candidates.candidate[0].shareOfTrainingInstances = 1.2
                self._check_reports_crashed(candidates, evaluator)

    def _check_reports_crashed(self, candidates, evaluator):
        evaluation_data = evaluator.evaluateCandidates(candidates)
        for report in evaluation_data.report:
            self.assertTrue(report.evaluationStatus != EvaluationData.SUCCESSFUL,
                            f"the evaluation cannot have been successfull, but the evaluation report was {report}")
        for candidate in candidates.candidate:
            self.assertIn(candidate.id, [report.candidate.id for report in evaluation_data.report],
                          f"the candidate {candidate.componentDescription} was given to the evaluator but does not appear in evaluation report {evaluation_data.report}")

def get_candidate_descs(evaluator):
    random_opt = RandomOptimizer()
    random_configurator.set_random_config(random_opt.getOptimizerConfig, random_opt.setOptimizerConfig, random_opt.resetOptimizerConfig)

    number_of_samples = 3
    searchspace = evaluator.getSearchSpace(emptyMessage())
    label = evaluator.getLabel(emptyMessage())
    functions = evaluator.getOptimizationFunction(emptyMessage())
    random_opt.setUp(SetUpRequest(searchSpace=searchspace, label=label, functions=functions))

    candidates = random_opt.requestCandidates(CandidateRequest(numberOfCandidates=number_of_samples))
    for candidate in candidates.candidate:
        candidate.shareOfTrainingInstances = 0.2
    candidates.runId = random.randrange(0, 40)
    return candidates

def get_wrong_candidate_desc(evaluator):
    searchspace = evaluator.getSearchSpace(emptyMessage())

    repo = Repository.parse_strings(searchspace.components, searchspace.nameOfSearchSpace)

    component = random.choice(repo.components)
    comp_instance = component.create_component_instance({}, {})
    # does not have satisfaction of requires interfaces if there are any
    comp_instance = comp_instance.json()

    comp_instance_with_nonsense_as_values = component.create_component_instance({}, {})
    for param in comp_instance_with_nonsense_as_values.component.parameters:
        comp_instance_with_nonsense_as_values.parameterValues[param.name] = 'non-sense'
    comp_instance_with_nonsense_as_values = comp_instance_with_nonsense_as_values.json()

    candidates = get_candidate_descs(evaluator)
    for candidate in candidates.candidate:
        candidate.componentDescription = comp_instance

    candidates.candidate[0].componentDescription = comp_instance_with_nonsense_as_values

    return candidates

def get_first_candidate_request(evaluator, number_of_samples):
    searchspace = evaluator.getSearchSpace(emptyMessage())
    label = evaluator.getLabel(emptyMessage())
    functions = evaluator.getOptimizationFunction(emptyMessage())
    first_candidate_request = CandidateRequest(numberOfCandidates=number_of_samples, searchSpace=searchspace,
                                               label=label, functions=functions)
    return first_candidate_request
