import os
import unittest
from pathlib import Path

from ConfigSpace import Configuration, ConfigurationSpace, Integer, ForbiddenInClause, EqualsCondition

from backend.optimizer.python import datastructures
from backend.optimizer.python.datastructures import Repository, Dependency
from backend.optimizer.python.smac_optimizer import repo_to_configspace_translator
from backend.optimizer.python.smac_optimizer.repo_to_configspace_translator import RepoToConfigspaceTranslator, \
    InvalidSearchSpaceForSmacException


class TestRepoToConfigspaceTranslator(unittest.TestCase):
    def setUp(self):
        path_file = os.path.dirname(os.path.realpath(__file__))
        root_path = path_file+"/../../"
        self.index_path = Path(root_path+"backend/test/testsearchspace/index.json")
        self.repo = Repository.parse_file(self.index_path)
        self.component = self.repo.get_component_with_name("base_component_a")
        self.translator = RepoToConfigspaceTranslator()
        self.deps = datastructures.extract_dependencies(self.component)

    def test_translator(self):
        self.setUp()
        self.translator.translate_repo_to_configspace(self.repo, "base_component_a")
        cs = self.translator.configuration_space
        default_values = {
            "criterion":"gini",
            "max_depth":6,
            "double_parameter":1.35,
            "boolean":"True",
            "boolean2":"True"
        }
        invalid_values = default_values.copy()
        invalid_values["max_depth"] = 2
        self.assertRaises(Exception, Configuration, (cs, invalid_values))
        invalid_values = default_values.copy()
        invalid_values["double_parameter"] = 2.1
        self.assertRaises(Exception, Configuration, (cs, invalid_values))

    def test_sort_dependencies(self):
        deps = datastructures.extract_dependencies(self.component)
        if not deps or len(deps) == 1:
            return
        sorted_deps = repo_to_configspace_translator.sort_dependencies(deps)
        sorted_deps_list = []
        for param_name in sorted_deps:
            sorted_deps_list.extend(sorted_deps[param_name])
        for index, dep in enumerate(sorted_deps_list):
            for second_index in range(index+1, len(sorted_deps_list)):
                self.assertNotEqual(dep.pre.parameter, sorted_deps_list[second_index].post.parameter)
        loop_dependency = Dependency()
        loop_dependency.pre = deps[0].post
        loop_dependency.post = deps[0].pre
        deps.append(loop_dependency)
        self.assertRaises(InvalidSearchSpaceForSmacException, repo_to_configspace_translator.sort_dependencies, deps)

    def test_make_subset_parameter(self):
        self.setUp()
        relevant_deps = []
        for dep in self.deps:
            if dep.post.parameter.name == "double_parameter":
                relevant_deps.append(dep)
        subset_parameter = self.translator._make_subset_parameter(relevant_deps, self.component.name)
        self.assertEqual(subset_parameter.lower, 1.3)
        self.assertEqual(subset_parameter.upper, 1.5)
        relevant_deps = []
        for dep in self.deps:
            if dep.post.parameter.name == "max_depth":
                relevant_deps.append(dep)
        subset_parameter = self.translator._make_subset_parameter(relevant_deps, self.component.name)
        print(subset_parameter.choices)
        self.assertEquals(set(subset_parameter.choices), {1, 5, 7, 9, 11}, msg=f"the intersection of the allowed values {subset_parameter.choices} is not correct")

    def test_one_element_powerset(self):
        my_list = [1]
        powerset = repo_to_configspace_translator.powerset(my_list)
        self.assertEqual(len(powerset), 2)


    def test_intersect_lists(self):
        list1 = [1, 2, 3, 4, 5]
        list2 = [2, 3, 4, 5, 6]
        list3 = [3, 4, 5, 6, 7]
        intersected_list = repo_to_configspace_translator.intersect_lists([list1, list2, list3])
        self.assertEqual(intersected_list, [3, 4, 5])
        intersected_list = repo_to_configspace_translator.intersect_lists([list1, []])
        self.assertEqual(intersected_list, [])

    def test_integrate_forbidden_constraints(self):
        cs = ConfigurationSpace()
        param = Integer(name="param_name", bounds=(0, 5), default=0)
        cs.add_hyperparameter(param)
        child_param =  Integer(name="child", bounds=(3, 5), default=5)
        cs.add_hyperparameter(child_param)
        cs.add_condition(EqualsCondition(child_param, param,2))
        forb_clause = ForbiddenInClause(param, [2, 3, 4])
        forb_clause2 = ForbiddenInClause(child_param, [4, 5])
        cs.add_forbidden_clause(forb_clause)
        cs.add_forbidden_clause(forb_clause2)

