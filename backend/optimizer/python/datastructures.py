"""
This module defines several classes related to representing and working with components 
in a machine learning pipeline.

Classes:
    - `AbstractParameter`: Abstract class for all types of parameters.
    - `CategorialParameter`: Class for representing categorical parameters with a fixed set of possible values.
    - `NumericalParameter`: Class for representing numerical parameters that can only be integers or floats.
    - `Component`: Base class for all kinds of components, such as classifiers or preprocessors.
    - `ComponentInstance`: An instance of a `Component` class.
    - `Repository`: Class for representing a repository of several components.
    - `LabelRepository`: A subclass of Repository that represents a set of components with a common label. 
"""
import json
from abc import ABC
import logging
import re
from typing import List, Any, Dict, Union, Type
from pathlib import Path

import pydantic
from pydantic import BaseModel, Field

from db.interface_pb2 import ConfigurableParameter



class InvalidSearchSpaceSyntaxError(Exception):
    def __init__(self, message):
        self.message = message

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class AbstractParameter(BaseModel, ABC):
    """
    Abstract class for all types of parameters.
    
    :param name: The name of the parameter.
    :type name: str
    :param default: The default value for the parameter.
    :type default: Any
    :param type: The type of the parameter, such as "int" or "double".
    :type type: str
    """
    name: str
    default: Any
    type: str


class CategorialParameter(AbstractParameter):
    """
    Class to represent CategorialParameter objects, which are parameters with a fixed set 
    of   values that can be either strings, ints, doubles or bools.

    :param name: name of the parameter
    :type name: str
    :param default: default value of the parameter
    :param values: list of possible values of the parameter
    :type values: List[str]
    """
    type: str = "cat"
    values: List[str]


class NumericalParameter(AbstractParameter):
    """
    Parameter class for numerical parameters, which can only be either integers or floats.

    :param name: name of the numerical parameter
    :type name: str
    :param default: default value of the numerical parameter
    :type default: Union[int, float]
    :param type: type of the numerical parameter, either "int" or "double"
    :type type: str
    :param min: minimum value of the numerical parameter
    :type min: Union[int, float]
    :param max: maximum value of the numerical parameter
    :type max: Union[int, float]
    """
    type: str
    min: Union[float, int]
    max: Union[float, int]


class BooleanParameter(AbstractParameter):
    """Parameter class for boolean parameters
    :param name: name of the boolean parameter
    :type name: str
    :param default: default value of the boolean parameter
    :type default: bool
    """
    type: str = "boolean"
    values = [True, False]


class Component(BaseModel):
    """
    The `Component` class is the base for all kinds of Components, such as Classifiers 
    or Preprocessors.
    
    :param name: The name of the component.
    :type name: str
    :param providedInterface: The names of the interfaces provided by this component.
    :type providedInterface: List[str]
    :param requiredInterface: The names and types of the interfaces required by this component.
    :type requiredInterface: List[Dict[str, str]]
    :param parameters: The parameters that can be specified for this component.
    :type parameters: List[Union[NumericalParameter, CategorialParameter, BooleanParameter]]
    :param dependencies: The dependencies of this component.
    :type dependencies: None | list[Dict[str, str]] | list[str], optional

    :raises ValueError: If the `dependencies` parameter is not None, an empty list, or a 
    list of dictionaries.
    """
    name: str
    providedInterface: List[str]
    requiredInterface: List[Dict[str, str]]
    parameters: List[Union[NumericalParameter, CategorialParameter, BooleanParameter]]
    dependencies: None | list[Dict[str, str]
                              ] | list[str] = Field(None, exclude=True)

    def create_component_instance(self,
                                  parameterValues: Dict[str, Any] = {},
                                  satisfactionOfRequiredInterfaces: Dict[str, 'ComponentInstance'] = {
                                  }
                                  ) -> 'ComponentInstance':
        """
        Create an instance of the component.
        
        :param parameterValues: The values for the component parameters.
        :type parameterValues: Dict[str, Any], optional
        :param satisfactionOfRequiredInterfaces: The interfaces required by this component and the component instances satisfying these interfaces.
        :type satisfactionOfRequiredInterfaces: Dict[str, 'ComponentInstance'], optional
        :return: An instance of the component.
        :rtype: `ComponentInstance`
        """
        ComponentInstance.update_forward_refs()
        return ComponentInstance(
            component=self,
            parameterValues=parameterValues,
            satisfactionOfRequiredInterfaces=satisfactionOfRequiredInterfaces
        )

    def extract_dependencies(self) -> Dict:
        """
        Extract the dependencies of this component, if present.
        Maps the preconditions name and value and the postcondition (resulting) name and value.
        Postcondition value can be a list of categorials or a list of floats.

        :return: A dictionary with the names and values of the preconditions and postconditions of the dependencies.
        :rtype: Dict
        """
        if self.dependencies is not None and len(self.dependencies) > 0:

            # Regular Expressions to extract relevant parts of dependency strings
            name_pre = re.findall(r'^[\S]+', self.dependencies[0]['pre'])[0]
            value_pre = re.findall(
                r'.*?\{(.*)\}.*', self.dependencies[0]['pre'])[0]

            name_post = re.findall(r'^[\S]+', self.dependencies[0]['post'])[0]
            value_post = re.findall(
                r'.*?\{(.*)\}.*', self.dependencies[0]['post'])[0]

            value_post = value_post.split(',')

            # Convert list elements to floats if they are numbers
            # Uncomment this when type of NumericalParameter is changed to numerical format
            # value_post = [float(value) if value.replace('.', '').isnumeric() else value for value in value_post]

        else:
            return {}

        return {"name_pre": name_pre, "value_pre": value_pre, "name_post": name_post, "value_post": value_post}


class ComponentInstance(BaseModel):
    """
    A class that represents the instance of a Component with specific values for its 
    parameters and mapping of required interfaces to specific ComponentInstance objects.

    :param component: Component instance
    :type component: Component
    :param parameterValues: A dictionary containing the values for the parameters of the `component`
    :type parameterValues: Dict[str, Any]
    :param satisfactionOfRequiredInterfaces: A dictionary mapping the names of the required interfaces
                                             to specific ComponentInstance objects
    :type satisfactionOfRequiredInterfaces: Dict[str, 'ComponentInstance']
    """
    component: Component
    parameterValues: Dict[str, Any]
    satisfactionOfRequiredInterfaces: Dict[str, 'ComponentInstance']


class Repository(BaseModel):
    """
    A class that represents the structure of the given json files.
    Example of such files can be seen in the db/data folder. 

    :param repository: The name of the repository.
    :type repository: str
    :param include: The list of files that should be included in the repository.
    :type include: list[str]
    :param components: The list of parsed Components in the repository.
    :type components: list[Component], optional
    """
    repository: str
    include: List[str]
    components: List[Component] = []

    @classmethod
    def parse_file(cls: Type['Repository'], path: Union[str, Path], **kwargs) -> 'Repository':
        """
        Parse a file and create a Repository instance.

        :param path: The file path.
        :type path: Union[str, Path]
        :param kwargs: Additional arguments to be passed to the parent class's parse_file method.
        :return: The Repository instance created from the parsed file.
        :rtype: Repository
        """
        repos = super().parse_file(path, **kwargs)
        repos._use_include(path)
        return repos

    def _use_include(self, index_path: Path):
        """
        Use the files specified in the include list to build the components list.

        :param index_path: The path of the index file.
        :type index_path: Path
        """
        data_path = index_path.parents[0]  # Remove index.json

        for path in self.include:
            complete_path = data_path / path
            repos = Repository.parse_file(complete_path)

            if not repos.include:
                repos._use_include(complete_path)
            self.components += repos.components

    @classmethod
    def parse_raw(cls: Type['Repository'], string: str, **kwargs) -> 'Repository':
        return super().parse_raw(string, **kwargs)

    @classmethod
    def parse_strings(cls: Type['Repository'], string_list: List[str], name: str, **kwargs) -> 'Repository':
        """
        Parse a string and create a Repository instance
        :param string_list: a list of strings that should be deserialized to a repository
        :type string_list: List[str]
        :param name: name of the repository
        :type name: str
        :param kwargs: Additional arguments to be passed to the parent class's parse_file method.
        :return: The Repository instance created from the parsed string
        :rtype Repository
        """
        try:
            repository = Repository.parse_raw('{"repository": "%s", "include": [], "components":[]}' % name)
            for string in string_list:
                repo = Repository.parse_raw(string, **kwargs)
                repository.components += repo.components
            if not repository.components:
                raise InvalidSearchSpaceSyntaxError(f"no components in search space {string_list}")
            return repository
        except json.decoder.JSONDecodeError as e:
            raise InvalidSearchSpaceSyntaxError(f"error while decoding jsons for search space {string_list}: {e.msg}")
        except pydantic.error_wrappers.ValidationError as e:
            raise InvalidSearchSpaceSyntaxError(f"error while mapping jsons to search space {string_list}: {e.errors()}")



    def create_label_repo(self, label: str) -> 'LabelRepository':
        """
        Create a LabelRepository instance with the specified label.

        :param label: The label to be used for the LabelRepository instance.
        :type label: str
        :return: The LabelRepository instance created from the repository with the specified label.
        :rtype: LabelRepository
        """
        label_components: list(Component) = []
        logging.info("label")
        logging.info(label)

        logging.info("components")
        logging.info(self.components)

        for component in self.components:
            if component.name == label or label in component.providedInterface:
                label_components.append(component)

        logging.info("label components")
        logging.info(label_components)

        return LabelRepository(
            repository=self.repository,
            include=[],
            components=label_components,
            label=label
        )

    def get_all_labels(self) -> list[str]:
        """
        Return all available labels, that includes the name of each component of the 
        repository as well as the providedInterfaces.

        :return: The list of all available labels.
        :rtype: list[str]
        """
        labels = set(
            interface for comp in self.components for interface in comp.providedInterface)
        names = set(comp.name for comp in self.components)
        return list(labels.union(names))

    def get_component_with_name(self, component_name):
        for component in self.components:
            if component.name == component_name:
                return component
        return None


class LabelRepository(Repository):
    """
    A subclass of Repository that represents a set of components with a common label.
    
    :param repository: The name of the repository.
    :type repository: str
    :param include: A list of paths to additional repositories to include.
    :type include: list of str
    :param components: A list of components in the repository.
    :type components: list of `Component`
    :param label: The label that defines the set of components in the repository.
    :type label: str
    """
    label: str


class InvalidSearchSpaceException(Exception):
    """configuration of the search space seems to not fit to the requirements for SMAC"""


class DependencyCondition:
    parameter: AbstractParameter
    min: float | int
    max: float | int
    cat_values: []
    is_range: bool = False

    def is_met(self, value):
        if self.is_range:
            return self.min <= value <= self.max
        else:
            return value in self.cat_values or str(value) in self.cat_values

    def __str__(self):
        if self.is_range:
            return f"{self.min} <= {self.parameter.name} <= {self.max}"
        else:
            return f"{self.parameter.name} in {self.cat_values}"


class Dependency:
    pre: DependencyCondition
    post: DependencyCondition

    def __str__(self):
        return f"Dependency: if pre: {self.pre} then post: {self.post}"


def extract_dependencies(component) -> list[Dependency]:
    deps = []
    if not component.dependencies:
        return []
    for index, dep_description in enumerate(component.dependencies):
        dependency = Dependency()
        name_of_pre_parameter = re.findall(r'^[\S]+', dep_description['pre'])[0]
        name_of_post_parameter = re.findall(r'^[\S]+', dep_description['post'])[0]
        for param in component.parameters:
            if param.name == name_of_pre_parameter:
                dependency.pre = DependencyCondition()
                dependency.pre.parameter = param
                break
        for param in component.parameters:
            if param.name == name_of_post_parameter:
                dependency.post = DependencyCondition()
                dependency.post.parameter = param
                break
        pre_values, is_range = _extract_dependency_values(dep_description['pre'], dependency.pre.parameter)
        if is_range:
            dependency.pre.is_range = True
            dependency.pre.min = pre_values[0]
            dependency.pre.max = pre_values[1]
        else:
            dependency.pre.cat_values = pre_values
        post_values, is_range = _extract_dependency_values(dep_description['post'], dependency.post.parameter)
        if is_range:
            dependency.post.is_range = True
            dependency.post.min = post_values[0]
            dependency.post.max = post_values[1]
        else:
            dependency.post.cat_values = post_values
        deps.append(dependency)
    return deps


def _extract_dependency_values(value_string, parameter):
    cat_values = re.findall(r'.*?\{(.*)\}.*', value_string)
    if len(cat_values) >= 1:
        values = cat_values[0].split(',')
        if parameter.type == "int":
            if not isinstance(values[0], int):
                values = list(map(int, values))
        elif parameter.type == "double":
            if not isinstance(values[0], float):
                values = list(map(float, values))
        else: # cat or weird boolean
            if isinstance(parameter.values[0], int):
                values = list(map(int, values))
            elif isinstance(parameter.values[0], float):
                values = list(map(float, values))
            if isinstance(parameter.values[0], bool):
                values = list(map(bool, values))
        return values, False
    else:
        try:
            value_range = re.findall(r'.*?[{\[](.*)[}\]].*', value_string)[0]
            value_range = value_range.split(',')
            value_range = list(map(float, value_range))
            return value_range, True
        except IndexError:
            raise InvalidSearchSpaceException(f"dependency with neither range nor values: {value_string}")


def check_valid_config_change(config_param: ConfigurableParameter, config: [ConfigurableParameter]) -> (bool, str):
    if config_param.name not in [param.name for param in config]:
        return False, f"configurable parameter {config_param.name} not found in configuration options for Evaluator"
    old_param = next((param for param in config if param.name == config_param.name))
    field_name = config_param.WhichOneof("value")
    if field_name == 'nonSetParameter':
        return True, ""
    value = getattr(config_param, field_name)

    if old_param.HasField('min'):
        minimum = old_param.min.intValue if old_param.paramType == ConfigurableParameter.INTEGER else old_param.min.doubleValue
        if value < minimum:
            return False, f"{config_param.name} has a minimum of {minimum}"
    if old_param.HasField('max'):
        maximum = old_param.max.intValue if old_param.paramType == ConfigurableParameter.INTEGER else old_param.max.doubleValue
        if value > maximum:
            return False, f"{config_param.name} has a maximum of {maximum}"
    if old_param.HasField('catDomain'):
        if field_name == 'subSet':
            for element in value.element:
                if element not in old_param.catDomain.catValues:
                    return False, f"{config_param.name} does not have the option {value}, only {config_param.catDomain.catValues}"
        else:
            if value not in old_param.catDomain.catValues:
                return False, f"{config_param.name} does not have the option {value}, only {config_param.catDomain.catValues}"
    return True, ""
