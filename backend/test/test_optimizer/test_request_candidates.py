import os
import random
import unittest
import json
from pathlib import Path

import grpc

from backend.optimizer.python.datastructures import Repository, Component, AbstractParameter, NumericalParameter, \
    BooleanParameter, CategorialParameter
from db.interface_pb2 import CandidateRequest, OptimizationFunction, SearchSpace, Label, EvaluationData, \
    EvaluationReport, Candidate, Function, SetUpRequest, emptyMessage
from backend.evaluator.python.searchspace import getSearchSpace
from backend.optimizer.python import datastructures
from backend.test.instantiate_components import ComponentInstantiation


smaller_test = True
number_of_samples = 2 if smaller_test else 3
number_of_configurations = 2 if smaller_test else 6
number_of_iterations = 2 if smaller_test else 4

class TestRequestCandidates(unittest.TestCase):
    optimizers: []
    evaluators: []

    @classmethod
    def setUpClass(cls):
        cls.optimizers = ComponentInstantiation().get_configured_optimizers()

    def test_with_test_search_space(self):
        for optimizer in self.optimizers:
            if optimizer.name != 'SmacOptimizer':
                break
            with self.subTest(f"optimizer: {optimizer.name}"):
                for label_name in ["base_component_a", "base_component_b", "interface_c", "ext_component_a", "interface_a"]:
                    with self.subTest(f"optimizer {optimizer.name} with label {label_name}"):
                        searchspace, repo = get_test_searchspace()
                        label = Label(name_of_label=label_name)
                        function_names = ["test_function_one", "test_function_two"]
                        functions = OptimizationFunction(optimizationFunctions=function_names)
                        set_up_request = SetUpRequest(searchSpace=searchspace, label=label
                                                          , functions=functions)
                        optimizer.setUp(set_up_request)
                        candidates = self.check_get_candidates(optimizer.requestCandidates, CandidateRequest(numberOfCandidates=number_of_samples), label.name_of_label, repo).candidate

                for j in range(0, number_of_iterations):
                    with self.subTest():
                        if j % 2 == 0:
                            evaluation_report = get_dummy_evaluation(candidates, functions)
                        else:
                            evaluation_report = get_unsuccessfull_evaluation(candidates, functions)
                        candidate_request = CandidateRequest(evaluationReport=evaluation_report, numberOfCandidates=number_of_samples)
                        candidates = self.check_get_candidates(optimizer.requestCandidates, candidate_request, label.name_of_label, repo).candidate


    #@unittest.skip("would cause the grpc connected components to crash")
    def test_exception_handling(self):
        for optimizer in self.optimizers:
            with self.subTest(f"testing search space exceptions with {optimizer.name}"):
                with self.subTest(f"testing empty searchspace for {optimizer.name}"):
                    components = []
                    name = "empty_search_space"
                    searchSpace = SearchSpace(nameOfSearchSpace=name, components=components)
                    label = Label(name_of_label="label")

                    set_up_report = optimizer.setUp(request=SetUpRequest(searchSpace=searchSpace, label=label))
                    self.assertTrue(not set_up_report.success, "the search space is empty, the set up should not be successfull")

                with self.subTest(f"testing empty strings searchspace with {optimizer.name}"):
                    components = ["", "", ""]
                    name = "empty_string_search_space"
                    searchSpace = SearchSpace(nameOfSearchSpace=name, components=components)

                    set_up_report = optimizer.setUp(request=SetUpRequest(searchSpace=searchSpace, label=label))
                    self.assertTrue(not set_up_report.success, "the search space is only empty strings, the set up should not be successfull")

                with self.subTest(f"testing nonsense string searchspace with {optimizer.name}"):
                    components = ["non_sense", "non_sense", "non_sense"]
                    name = "empty_string_search_space"
                    searchSpace = SearchSpace(nameOfSearchSpace=name, components=components)

                    set_up_report = optimizer.setUp(request=SetUpRequest(searchSpace=searchSpace, label=label))
                    self.assertTrue(not set_up_report.success, "the search space is nonsense, the set up should not be successfull")

                with self.subTest(f"testing {optimizer.name} with a label thats not in the repository"):
                    label = Label(name_of_label="non-sense-label")
                    searchSpace, repo = get_test_searchspace()
                    set_up_report = optimizer.setUp(request=SetUpRequest(searchSpace=searchSpace, label=label))

                    if set_up_report.success:
                        candidates = optimizer.requestCandidates(request=CandidateRequest(numberOfCandidates=2))
                        self.assertTrue(not candidates, "the label does not exist in the search space so there should not be candidates")

                with self.subTest(f"testing {optimizer.name} with a negative number of components"):
                    label = Label(name_of_label="base_component_a") #"interface_a"
                    searchSpace, repo = get_test_searchspace()
                    set_up_report = optimizer.setUp(request=SetUpRequest(searchSpace=searchSpace, label=label))

                    self.assertTrue(set_up_report.success)
                    try:
                        candidates = optimizer.requestCandidates(request=CandidateRequest(numberOfCandidates=-1))
                        self.assertTrue(not candidates, f"there should not be candidates in the list, a negative number.")
                    except AttributeError:
                        # gets thrown if the grpc says it cannot work with negative numbers.
                        pass
            try:
                config = optimizer.getOptimizerConfig(emptyMessage())
            except grpc._channel._InactiveRpcError:
                #todo.
                pass


    def check_get_candidates(self, request_candidates, candidate_request, label:str, repo):
        candidates = request_candidates(candidate_request)
        for candidate in candidates.candidate:
            component_description = json.loads(candidate.componentDescription)
            component = self.check_and_get_suitable_subcomponent(component_description['component']['name'], label, repo)
            self.check_component_description(component_description, repo, component)
        return candidates

    def check_and_get_suitable_subcomponent(self, component_name, req_interface, repo:Repository):
            subcomponent = repo.get_component_with_name(component_name)
            msg = f"no component in repository with the name {component_name}"
            self.assertTrue((subcomponent is not None), msg)
            if req_interface != component_name:
                msg = f"provided subcomponent {component_name} does not provide the required interface {req_interface}"
                labels = subcomponent.providedInterface
                self.assertIn(req_interface, labels, msg)
            return subcomponent

    def check_component_description(self, description, repo, component:Component):
            for parameter in component.parameters:
                msg = (f"no given value for the parameter {parameter.name} of component {component.name}, "
                    f"\nCandidate description: {description}")
                if hasattr(parameter, "min") and hasattr(parameter, "max"):
                    if parameter.min != parameter.max:
                        self.assertIn(parameter.name, description['parameterValues'], msg)
                        parameter_value = description['parameterValues'][parameter.name]
                        self.check_parameter_value(parameter_value, parameter)
                else:
                    parameter_value = description['parameterValues'][parameter.name]
                    self.check_parameter_value(parameter_value, parameter)
            self.check_dependency_values(component, description)
            for req_i in component.requiredInterface:
                subcomponent_description = description['satisfactionOfRequiredInterfaces'][req_i['id']]
                subcomponent = self.check_and_get_suitable_subcomponent(subcomponent_description['component']['name'], req_i['name'], repo)
                self.check_component_description(subcomponent_description, repo, subcomponent)

    def check_parameter_value(self, parameter_value, parameter: AbstractParameter):
            if isinstance(parameter, CategorialParameter):
                msg = f"the given value {parameter_value} is not a possible value for the parameter {parameter.name}"
                self.assertIn(parameter_value, parameter.values, msg)
            elif isinstance(parameter, NumericalParameter):
                msg = (f"the given value {parameter_value} is not within bounds {parameter.min} and {parameter.max} "
                       f"for the parameter {parameter.name}")
                self.assertTrue((parameter.max >= parameter_value >= parameter.min), msg)
            elif isinstance(parameter, BooleanParameter):
                msg = (f"the given value {parameter_value} is not a possible value for the parameter {parameter.name} "
                    f"of type boolean")
                self.assertIn(parameter_value, [True, False, "True", "False", "true", "false"], msg)

    def check_dependency_values(self, component, description):
        deps = datastructures.extract_dependencies(component)
        for dependency in deps:
            pre_value = description['parameterValues'][dependency.pre.parameter.name]
            post_value = description['parameterValues'][dependency.post.parameter.name]
            if dependency.pre.is_range:
                if pre_value < dependency.pre.min or pre_value > dependency.pre.max:
                    break
            else:
                if pre_value not in dependency.pre.cat_values:
                    break
            # here the dependency should take hold
            msg = f"a dependency seems to have been ignored: {dependency} with the parameters set as {pre_value} and {post_value}"
            if dependency.post.is_range:
                self.assertTrue(dependency.post.min <= post_value <= dependency.post.max, msg)
            else:
                self.assertIn(post_value, dependency.post.cat_values, msg)


def get_dummy_evaluation(candidates: list[Candidate], functions):
    functions_with_value = []
    for function in functions.optimizationFunctions:
        functions_with_value.append(Function(name=function, result=0.5))
    report = list(map(lambda candidate: EvaluationData(candidate=candidate, function=functions_with_value, id=candidate.id,
                                                       evaluationStatus=EvaluationData.SUCCESSFUL), candidates))
    return EvaluationReport(report=report)

def get_unsuccessfull_evaluation(candidates: list[Candidate], functions):
    report = list(map(lambda candidate: EvaluationData(candidate=candidate, id=candidate.id,
                                                       evaluationStatus=EvaluationData.CRASH_ONFIT), candidates))
    return EvaluationReport(report=report)

def get_test_searchspace():
    path_file = os.path.dirname(os.path.realpath(__file__))
    root_path = path_file+"/../../../"
    index_path = root_path+"/backend/test/testsearchspace/index.json"
    repo = Repository.parse_file(Path(index_path))
    components, labels = getSearchSpace(index_path)
    searchspace = SearchSpace(nameOfSearchSpace=index_path, components=components)
    return searchspace, repo
