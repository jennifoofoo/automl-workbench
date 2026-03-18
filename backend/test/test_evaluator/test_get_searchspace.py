import unittest
from graphlib import TopologicalSorter, CycleError

from db.interface_pb2 import emptyMessage
from optimizer.python import datastructures
from optimizer.python.datastructures import Repository
from test import random_configurator
from test.instantiate_components import ComponentInstantiation
from test.random_configurator import ConfigurationException



class TestGetSearchspace(unittest.TestCase):
    def test_get_search_space(self):
        print("[INFO] bugs in datastructures could also be the problem.")
        evaluators = ComponentInstantiation().get_configured_evaluators()
        # the searchspace changes depending on the config.
        number_of_configs = 8
        for new_config in range(0, number_of_configs):
            for evaluator in evaluators:
                evaluator.resetEvaluatorConfig(request=emptyMessage())
                try:
                    random_configurator.set_random_config(evaluator.getEvaluatorConfig, evaluator.setEvaluatorConfig, evaluator.resetEvaluatorConfig)
                except ConfigurationException:
                    print(f"[CAUTION] was not able to get a running configuration for Evaluator {evaluator.name}"
                          f", if tests for this one fail it might be because of that.")
                label = evaluator.getLabel(request=emptyMessage())
                print(f"Evaluator with label {label}")
                with self.subTest(evaluator=evaluator, msg=f"Test with evaluator {evaluator.name} and label {label}"):
                    searchspace = evaluator.getSearchSpace(emptyMessage())
                    self.assertTrue(searchspace.components, f"SearchSpace of {evaluator} does not have components")
                    repo = Repository.parse_strings(searchspace.components, searchspace.nameOfSearchSpace)
                    self.check_every_required_label_available(repo)
                    self.check_default_config_constraints(repo)
                    self.check_is_acyclic(repo)

    def check_every_required_label_available(self, repo: Repository):
        with self.subTest():
            labels = repo.get_all_labels()
            for component in repo.components:
                for req_i in component.requiredInterface:
                    self.assertIn(req_i['name'], labels,
                                  f"the required interface {req_i['name']} of component {component.name}"
                                  f" is not in the labels of the repo")

    def check_default_config_constraints(self, repo: Repository):
        with self.subTest():
            for component in repo.components:
                constraints = datastructures.extract_dependencies(component)
                param_values = {}
                for param in component.parameters:
                    param_values[param.name] = param.default
                for constraint in constraints:
                    if constraint.pre.is_met(param_values[constraint.pre.parameter.name]):
                        self.assertTrue(constraint.post.is_met(param_values[constraint.post.parameter.name]),
                                        f"Constraint {constraint} of component {component.name}"
                                        f" is not met by default config {param_values}")

    def check_is_acyclic(self, repo):
        with self.subTest():
            edges = []
            for component in repo.components:
                edges.extend([(component_prov_i, component.name) for component_prov_i in component.providedInterface])
                edges.extend(
                    [(component.name, component_req_i['name']) for component_req_i in component.requiredInterface])
            graph = {}
            for label in repo.get_all_labels():
                graph[label] = [edge[0] for edge in edges if edge[1] == label]
            try:
                TopologicalSorter(graph=graph)
            except CycleError:
                self.fail('There seems to be a cycle in the repository.')


if __name__ == '__main__':
    unittest.main()
