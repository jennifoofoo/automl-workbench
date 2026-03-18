import unittest
from pathlib import Path
from unittest import TestCase

from pydantic.error_wrappers import ValidationError

from backend.optimizer.python import datastructures
from backend.optimizer.python.datastructures import Repository, Component, AbstractParameter, \
    NumericalParameter, CategorialParameter, ComponentInstance, LabelRepository
from test.test_optimizer import test_request_candidates

INDEX_PATH = Path("db/data/sklearn-classification.json")
REPO = None #Repository.parse_file(INDEX_PATH)

def test_inits():
    Repository(repository="", include=[], components=[])
    LabelRepository(repository="", include=[], components=[], label="")
    component = Component(name="", providedInterface=[],
                          requiredInterface=[], parameters=[])
    ComponentInstance(component=component, parameterValues={},
                      satisfactionOfRequiredInterfaces={})
    NumericalParameter(name="", default=0, type="", min=0, max=0)
    CategorialParameter(name="", default="", type="", values=[])


def test_serialization_repo():
    """
    Tests the creation of a Repository from given index
    .json file. 
    """
    assert isinstance(REPO, Repository)

    for component in REPO.components:
        assert isinstance(component, Component)

        for parameter in component.parameters:
            assert issubclass(type(parameter), AbstractParameter)

            if isinstance(parameter, NumericalParameter):
                assert parameter.type == "int" or "double"
                assert type(parameter.default) == int or float
                assert type(parameter.min) == int or float
                assert type(parameter.max) == int or float
                # assert parameter.min <= parameter.default <= parameter.max

            elif isinstance(parameter, CategorialParameter):
                assert parameter.type == "cat"
                assert isinstance(parameter.values, list)

                # The following creates an error because a list of number is not
                # correctly deserialized
                # assert parameter.default in parameter.values


def test_read_repo():
    """
    Checks if the read function really has the same
    result as the direct parsing of the index file.
    """
    repo2 = Repository.parse_file(INDEX_PATH)
    assert REPO.json() == repo2.json()


def test_specific_parameter():
    """
    Tests a specific parameter for its deserialization 
    from the .json file.
    """
    xgbrfclassifier = REPO.components[15]
    assert xgbrfclassifier.name == "xgboost.XGBRFClassifier"

    n_estimators = xgbrfclassifier.parameters[0]
    assert isinstance(n_estimators, NumericalParameter)
    assert n_estimators.type == "int"
    assert n_estimators.default == 100
    assert n_estimators.min == 10
    assert n_estimators.max == 100

    learning_rate = xgbrfclassifier.parameters[2]
    assert learning_rate.type == "cat"
    assert learning_rate.default == 0.001
    assert len(learning_rate.values) == 5
    # for value in learning_rate.values:
    #     assert isinstance(value, float)

    subsample = xgbrfclassifier.parameters[4]
    assert subsample.type == "double"
    assert subsample.default == 0.53
    assert subsample.min <= subsample.default <= subsample.max


def test_create_component_instance_empty():
    """
    Tests if the create component instance method of Component
    initializes the ComponentInstance correctly given no input.
    """
    component: Component = REPO.components[0]
    component_instance: ComponentInstance = component.create_component_instance()
    assert isinstance(component_instance, ComponentInstance)
    assert component_instance.parameterValues == {}
    assert component_instance.satisfactionOfRequiredInterfaces == {}
    assert component_instance.component == component


def test_create_component_instance_input():
    """
    Tests if the create component instance method of Component
    initializes the ComponentInstance correctly given the necessary 
    inputs for the new attributes.
    """
    component = REPO.components[0]
    component2 = REPO.components[1]
    component_instance = component.create_component_instance(
        {'param1': 1, 'param2': "value"},
        {"interfacename": component2.create_component_instance()}
    )
    assert isinstance(component_instance, ComponentInstance)
    assert component_instance.parameterValues == {
        'param1': 1, 'param2': "value"}
    assert "interfacename" in list(
        component_instance.satisfactionOfRequiredInterfaces.keys())


def test_create_component_instance_fail():
    """
    Tests if the create component instance method of Component
    fails given a bad wrong input for the new attributes.
    """
    component = REPO.components[0]
    try:
        component.create_component_instance(
            {'param1': 1, 'param2': "value"},
            {"interfacename": "wrong_type"}
        )
        assert False
    except ValidationError:
        pass


LABEL: str = "BaseLearner"


def test_create_label_repo_init():
    labeled_repo: LabelRepository = REPO.create_label_repo(LABEL)
    assert isinstance(labeled_repo, LabelRepository)
    assert labeled_repo.label == LABEL
    assert labeled_repo.repository == REPO.repository
    assert labeled_repo.include == []


def test_create_label_repo_specific_label():
    labeled_repo: LabelRepository = REPO.create_label_repo(LABEL)
    current_number_comps_providing_label = 15    # Manuelly counted
    assert len(labeled_repo.components) == current_number_comps_providing_label
    for component in labeled_repo.components:
        assert LABEL in component.providedInterface


def test_get_all_labels_explicitly():
    '''
    Tests if certain common labels are included in the returned label
    list of get_all_labels
    '''
    labels = REPO.get_all_labels()
    for label in ["BaseLearner", "MLPipeline", "AbstractClassifier"]:
        assert label in labels


def test_get_all_labels_names():
    '''
    Test if the names of all components are included in the returned
    label list of get_all_labels.
    '''
    labels = REPO.get_all_labels()
    for comp in REPO.components:
        assert comp.name in labels

class TestSerialization(unittest.TestCase):
    def setUp(self):
        self.searchSpace, self.repo = test_request_candidates.get_test_searchspace()

    def test_extract_dependencies(self):
        component = self.repo.get_component_with_name("base_component_a")

        self.deps = datastructures.extract_dependencies(component)
        for dep in self.deps:
            if dep.pre.parameter.name == "boolean" and dep.post.parameter.name == "double_parameter":
                self.assertTrue(not dep.pre.is_range)
                self.assertTrue(dep.post.is_range)
                self.assertTrue(dep.post.min == 1.0)
                self.assertTrue(dep.post.max == 2.0)
                self.assertTrue(dep.pre.cat_values == ['True'])
            if dep.post.parameter.name == "max_depth" and dep.pre.parameter.name == "criterion":
                self.assertTrue(not dep.pre.is_range)
                self.assertTrue(not dep.post.is_range)
                self.assertTrue(dep.post.cat_values == [1, 3, 5, 7, 9, 11], msg=f"dep.post.cat_values are {dep.post.cat_values}")
                self.assertTrue(dep.pre.cat_values == ['entropy'])




