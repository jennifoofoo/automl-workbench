import os
from pathlib import Path
import random
from backend.optimizer.python.datastructures import Repository, ComponentInstance, Component, NumericalParameter, CategorialParameter
from backend.optimizer.python.random_optimizer.random_optimizer import RandomOptimizer

path_file = os.path.dirname(os.path.realpath(__file__))
root_path = path_file+"/../../"
INDEX_PATH = Path(root_path+"db/data/sklearn-classification.json")
REPO = Repository.parse_file(INDEX_PATH)
RANDOM_OPTIMIZER = RandomOptimizer()
RANDOM_OPTIMIZER.index_path = INDEX_PATH
CONFIG = RANDOM_OPTIMIZER.getOptimizerConfig()



def test_run_learner():
    '''
    Test one search run of RandomOptimizer for hardcoded label
    BaseLearner.
    '''
    RANDOM_OPTIMIZER.label: str = "BaseLearner"
    json_str_lst: list[str] = RANDOM_OPTIMIZER.run()
    assert isinstance(json_str_lst[0], str)


def test_run_pipe():
    '''
    Test one search run of RandomOptimizer for hardcoded label
    MLPipeline which include recursive call of search.
    '''
    RANDOM_OPTIMIZER.label: str = "MLPipeline"
    json_str_lst: list[str] = RANDOM_OPTIMIZER.run()
    assert isinstance(json_str_lst[0], str)


def test_run_preprocessor_name():
    '''
    Test one search run of RandomOptimizer for hardcoded label
    sklearn.ensemble.ExtraTreesClassifier which is a name of a specific component.
    '''
    RANDOM_OPTIMIZER.label: str = "sklearn.ensemble.ExtraTreesClassifier"
    json_str_lst: list[str] = RANDOM_OPTIMIZER.run()
    assert isinstance(json_str_lst[0], str)


def test_search_parameters_one_layer():
    '''
    Test the parameter search which means the initialization of randomly searched
    values within the given domain.
    '''
    bernoulli_classifier: Component = REPO.components[0]
    assert bernoulli_classifier.name == "sklearn.naive_bayes.BernoulliNB"
    input_list: list[ComponentInstance] = [
        bernoulli_classifier.create_component_instance()]

    output: list[ComponentInstance] = RANDOM_OPTIMIZER.search_parameters(
        input_list)
    comp_inst: ComponentInstance = output[0]

    assert comp_inst.component.name == bernoulli_classifier.name
    assert comp_inst.component.providedInterface == bernoulli_classifier.providedInterface
    assert comp_inst.component.requiredInterface == bernoulli_classifier.requiredInterface
    assert comp_inst.component.parameters == bernoulli_classifier.parameters

    param_values = comp_inst.parameterValues
    for param in comp_inst.component.parameters:
        assert param.name in param_values.keys()
        if isinstance(param, NumericalParameter):
            assert param.min <= param_values[param.name] <= param.max
        elif isinstance(param, CategorialParameter):
            assert param_values[param.name] in param.values


def test_search_parameters_more_layers():
    '''
    Test the parameter search which means the initialization of randomly searched
    values within the given domain. This function includes the recursive search
    by looking for the MLPipeline component.
    '''
    two_step_pipeline: Component = REPO.components[-1]
    assert two_step_pipeline.name == "sklearn.pipeline.make_pipeline"

    classifier: ComponentInstance = REPO.components[0].create_component_instance(
    )
    preprocessor: ComponentInstance = REPO.components[-2].create_component_instance(
    )
    required = {classifier.component.name: classifier,
                preprocessor.component.name: preprocessor}
    input_list: list[ComponentInstance] = \
        [two_step_pipeline.create_component_instance(
            satisfactionOfRequiredInterfaces=required)]

    output: list[ComponentInstance] = RANDOM_OPTIMIZER.search_parameters(
        input_list)
    comp_inst: ComponentInstance = output[0]

    for comp in comp_inst.satisfactionOfRequiredInterfaces.values():
        param_values = comp.parameterValues
        for param in comp.component.parameters:
            assert param.name in param_values.keys()
            if isinstance(param, NumericalParameter):
                assert param.min <= param_values[param.name] <= param.max
            elif isinstance(param, CategorialParameter):
                assert param_values[param.name] in param.values


def test_run_search_component():
    '''
    Test a run if the component search using the given label BaseLearner.
    '''
    label: str = "BaseLearner"
    output: ComponentInstance = RANDOM_OPTIMIZER.search_component(label, REPO)
    assert isinstance(output, ComponentInstance)


def test_search_component_not_with_required_interfaces():
    '''
    Test a run if the component search using the given label AbstractClassifier which
    has no required interfaces.
    '''
    label: str = "AbstractClassifier"
    assert label == "AbstractClassifier"
    random.seed(10)
    output: ComponentInstance = RANDOM_OPTIMIZER.search_component(label, REPO)
    assert output.component.requiredInterface == []
    assert output.component.name == "sklearn.tree.DecisionTreeClassifier"
    assert output.component.providedInterface[0] == "AbstractClassifier"


def test_extract_dependencies_specific_component():
    '''
    Test the dependency condition extract function of the Component class
    for a specific component called sklearn.naive_bayes.BernoulliNB.
    '''
    bernoulli_classifier: Component = REPO.components[0]
    assert bernoulli_classifier.name == "sklearn.naive_bayes.BernoulliNB"
    input_list: list[ComponentInstance] = [
        bernoulli_classifier.create_component_instance()]

    output: list[ComponentInstance] = RANDOM_OPTIMIZER.search_parameters(
        input_list)
    comp_inst: ComponentInstance = output[0]

    dependencies = comp_inst.component.extract_dependencies()
    assert dependencies == {"name_pre": "fit_prior", "value_pre": "True",
                            "name_post": "alpha", "value_post": ['0.02', '0.01', '0.0124']}


def test_extract_dependencies_general():
    '''
    Test the dependency condition extract function of the Component class
    for every classifier in the Repository.
    '''
    input_list: list[ComponentInstance] = [
        classifier.create_component_instance() for classifier in REPO.components]
    output: list[ComponentInstance] = RANDOM_OPTIMIZER.search_parameters(
        input_list)

    for comp_inst in output:
        dependency = comp_inst.component.extract_dependencies()
        if comp_inst.component.dependencies:
            assert list(dependency.keys()) == [
                "name_pre", "value_pre", "name_post", "value_post"]
        else:
            assert dependency == {}


def test_dependencies_validation_specific_component():
    '''
    Test the dependency condition of a specific component called
    sklearn.naive_bayes.BernoulliNB.
    '''
    bernoulli_classifier: Component = REPO.components[0]
    assert bernoulli_classifier.name == "sklearn.naive_bayes.BernoulliNB"
    input_list: list[ComponentInstance] = [
        bernoulli_classifier.create_component_instance()]

    output: list[ComponentInstance] = RANDOM_OPTIMIZER.search_parameters(
        input_list)
    comp_inst: ComponentInstance = output[0]

    alpha_param, fit_prior_param = comp_inst.component.parameters
    if fit_prior_param:
        assert fit_prior_param.name == 'fit_prior'
        if fit_prior_param.default is True:
            assert alpha_param in [0.02, 0.01, 0.0124]


def test_dependencies_validation_general():
    '''
    Test the dependency condition of all classifiers with randomly instantiated
    parameters in general.
    '''
    input_list: list[ComponentInstance] = [
        classifier.create_component_instance() for classifier in REPO.components]
    output: list[ComponentInstance] = RANDOM_OPTIMIZER.search_parameters(
        input_list)

    for comp_inst in output:
        if comp_inst.component.dependencies:
            dependency = comp_inst.component.extract_dependencies()
            for param in comp_inst.component.parameters:
                condition1 = param.name == dependency['name_post']
                condition2 = comp_inst.parameterValues[dependency["name_pre"]] == "True"
                if condition1 and condition2:
                    assert param.values == dependency['value_post']


def test_get_config():
    '''
    Test the get config method of RandomOptimizer by validating the returned
    object's attributes.
    '''
    assert len(CONFIG.parameters) == 1
    config_parameter = CONFIG.parameters[0]
    assert config_parameter.name == 'SEED'
    assert isinstance(config_parameter.intValue, int)
    assert config_parameter.min.intMin == 0


def test_set_config():
    '''
    Test the set config method of RandomOptimizer by creating a new Config
    object and validating if the value is correctly saved.
    '''
    CONFIG.parameters[0].intValue = 42
    assert CONFIG.parameters[0].intValue == 42

    RANDOM_OPTIMIZER.setOptimizerConfig(request=CONFIG)
    assert RANDOM_OPTIMIZER.CONFIG[0].intValue == 42
