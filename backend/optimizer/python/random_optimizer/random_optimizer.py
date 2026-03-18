"""
Module for RandomOptimizer class that implements an optimization service which provides a random search for components.

The RandomOptimizer class implements an optimization service that reads in a repository of a specified format 
(See the db/data folder for some examples) and creates a list of component instances and returns a list of 
JSON strings representing the components after initializing their parameters. The optimization is performed 
by searching for components and their required interfaces and initializing the parameters randomly.

Classes:
    RandomOptimizer: implements the optimization service which provides a random search for components.

Methods:
    run: Searches for components and their required interfaces and returns the list of initialized components as JSON strings.
    search_component: Searches a component and its required interfaces and returns the component instance.
    search_parameters: Initializes parameters for each component in the list.
    _search_param: Initializes parameters for a single component.
    _initialize_parameter: Initializes either a numerical or categorical parameter with a random value.
    getOptimizerConfig: Returns the configuration options for the optimizer.
    setOptimizerConfig: Sets the configuration options for the optimizer.

Attributes:
    CONFIG: list of ConfigurableParameter objects representing the configuration options for the optimizer.
"""

import logging
import random, argparse
from db.interface_pb2 import ConfigOptions, SuccessReport, ConfigurableParameter, emptyMessage, NumericalValue, SetUpRequest
from backend.optimizer.python.datastructures import Repository, ComponentInstance, NumericalParameter, \
    CategorialParameter, BooleanParameter, check_valid_config_change, extract_dependencies, Dependency, \
    InvalidSearchSpaceSyntaxError
from backend.optimizer.python.optimization_service import OptimizationService

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)



class RandomOptimizer(OptimizationService):
    """
    The RandomOptimizer class implements an optimization algorithm that searches for components
    in a repository, initializes the parameters for each of those components, and returns a 
    list of initialized components in JSON format.
    """
    CONFIG: list[ConfigurableParameter] = [
        ConfigurableParameter(name="SEED", paramType=ConfigurableParameter.INTEGER, nonSetParameter=emptyMessage(), min=NumericalValue(intValue=0))
    ]

    #random.seed(CONFIG[0].intValue)
    def setUp(self, request: SetUpRequest, context= None) -> SuccessReport:
        super().setUp(request=request, context=context)
        try:
            self.repo = Repository.parse_strings(self.stringSearchSpace, self.searchSpaceName)
        except InvalidSearchSpaceSyntaxError as e:
            return SuccessReport(success=False, errorDescription=e.message)
        if self.label not in self.repo.get_all_labels():
            return SuccessReport(success=False, errorDescription="The provided label is not part of the search space")
        return SuccessReport(success=True)

    def run(self) -> list[str]:
        """
        Executes the search and returns the initialized components as a list of JSON strings.

        :return: list of str
            A list of JSON strings representing the initialized components that match the search criteria.
        """
        repo = self.repo
        component_instance: list[ComponentInstance] = [self.search_component(self.label, repo) for _
                                                       in range(0, self.number_of_candidates)]
        initialized_component: list[ComponentInstance] = self.search_parameters(component_instance)
        json_string: list[str] = [comp.json()
                                  for comp in initialized_component]
        return json_string

    def search_component(self, label: str, repo: Repository) -> ComponentInstance:
        """
        Search for a component and its required interfaces, and return the component instance.
        
        :param label: The label of the component to search for.
        :type label: str
        :param repo: The repository to search for the component in.
        :type repo: Repository
        :return: The instance of the found component.
        :rtype: ComponentInstance
        """
        label_repo = repo.create_label_repo(label)
        logging.info("label repo")
        logging.info(label_repo)
        # random choice of all components
        component = random.choice(label_repo.components)
        logging.info("component")
        logging.info(component)
        comp_instance = component.create_component_instance({}, {})

        for required in comp_instance.component.requiredInterface:
            # Calls the searchRequired method for each required interface.
            comp_instance.satisfactionOfRequiredInterfaces[required['id']] = (self.search_component(required['name'],
                                                                                                    repo))
        return comp_instance

    def search_parameters(self, components: list[ComponentInstance]) -> list[ComponentInstance]:
        """
        Searches and initializes parameters for a list of ComponentInstances.

        :param components: A list of ComponentInstances for which parameters need to be initialized.
        :type components: list[ComponentInstance]
        :return: A list of ComponentInstances with initialized parameterValues.
        :rtype: list[ComponentInstance]
        """
        return [self._search_param(comp) for comp in components]

    def _search_param(self, comp: ComponentInstance) -> ComponentInstance:
        """
        Searches for and initializes the parameters for a given ComponentInstance. 

        :param comp: A single instance of the Component class.
        :type comp: ComponentInstance
        :return: The ComponentInstance with initialized parameter values.
        :rtype: ComponentInstance
        """
        # Initialize every parameter in current component
        for param in comp.component.parameters:
            comp.parameterValues[param.name] = self._initialize_parameter(
                param)

        # Check for active dependencies
        deps = extract_dependencies(comp.component)
        if deps:
            for param in comp.component.parameters:
                # adjust the value space for param if the precondition is True
                for dep in deps:
                    if param.name == dep.post.parameter.name:
                        if dep.pre.is_met(comp.parameterValues[dep.pre.parameter.name]):
                            if not dep.post.is_met(comp.parameterValues[param.name]):
                                comp.parameterValues[param.name] = self._initialize_parameter(param, dep)

        # Repeat the procedure for every requiredInterface
        for req_name, req_comp in comp.satisfactionOfRequiredInterfaces.items():
            comp.satisfactionOfRequiredInterfaces[req_name] = self._search_param(
                req_comp)

        return comp

    def _initialize_parameter(self, param: NumericalParameter | CategorialParameter | BooleanParameter,
                              dependency: Dependency = None):
        """
        Initializes the given parameter by returning a random value. The type of value returned 
        depends on whether the parameter is a NumericalParameter or a CategorialParameter.

        :param param: The NumericalParameter, CategorialParameter or BooleanParameter to initialize.
        :type param: NumericalParameter | CategorialParameter | BooleanParameter
        :return: A random value within the specified range for a NumericalParameter, or a random 
                element from the values list for a CategorialParameter, or a random choice between true and false.
        :rtype: int or double or any
        """
        if isinstance(param, NumericalParameter):
            if param.type == "int":
                if dependency:
                    if dependency.post.is_range:
                        return random.randint(dependency.post.min, dependency.post.max)
                    else:
                        return random.choice(dependency.post.cat_values)
                return random.randint(param.min, param.max)
            elif param.type == "double":
                # Round might be necessary
                if dependency:
                    if dependency.post.is_range:
                        return random.uniform(dependency.post.min, dependency.post.max)
                    else:
                        return random.choice(dependency.post.cat_values)
                else: return random.uniform(param.min, param.max)
            raise ValueError("Unknown numericalparametertype!")
        elif isinstance(param, CategorialParameter):
            if dependency:
                return random.choice(dependency.post.cat_values)
            return random.choice(param.values)
        elif isinstance(param, BooleanParameter):
            if dependency:
                return random.choice(dependency.post.cat_values)
            return bool(random.getrandbits(1))
        raise ValueError(f"Unknown parametertype: {type(param)}!")

    def getOptimizerConfig(self, request: emptyMessage = None, context=None) -> ConfigOptions:
        """
        Returns a ConfigOptions object containing the optimizer's configuration parameters.

        :param request: An emptyMessage object to handle incoming requests (default: None).
        :param context: The context for handling the request (default: None).
        :return: A ConfigOptions object with the optimizer's configuration parameters.
        """
        return ConfigOptions(parameters=self.CONFIG)

    def setOptimizerConfig(self, request: ConfigurableParameter, context=None) -> SuccessReport:
        """
        Set the optimizer configuration options as provided in the `ConfigOptions` request object.

        :param request: The `ConfigOptions` request object containing the configuration options to set.
        :param context: The context in which the request was made (optional).
        :return: A `SuccessReport` indicating whether the configuration options were successfully set or not.
        """
        success, error_str = check_valid_config_change(request, self.CONFIG)
        if not success:
            return SuccessReport(success=success, errorDescription=error_str,
                                 updatedConfigOptions=ConfigOptions(parameters=self.CONFIG))
        for n, parameter in enumerate(self.CONFIG):
            if parameter.name == request.name:
                self.CONFIG[n] = request
                break
        random.seed(self.CONFIG[0].intValue)
        return SuccessReport(success=True, updatedConfigOptions=ConfigOptions(parameters=self.CONFIG))

    def resetOptimizerConfig(self, request: emptyMessage, context=None) ->ConfigOptions:
        return ConfigOptions(parameters=[ConfigurableParameter(name="SEED", paramType=ConfigurableParameter.INTEGER, nonSetParameter=emptyMessage(), min=NumericalValue(intValue=0))])



def main():
    parser = argparse.ArgumentParser(description='connect to flask_server')
    parser.add_argument('--flask_server_port', '--fsp', metavar='fsp', default=50050, type = str, help='enter flask-server port or use the default port by not using this argument')
    parser.add_argument('--start_with_standard_port', '--sp', help='Use the standard_port', action='store_true')
    args = parser.parse_args()
    flask_server_port = args.flask_server_port
    start_with_standard_port = args.start_with_standard_port
    if not start_with_standard_port:
        RandomOptimizer().start_optimizer_servicer(flask_server_port)
    else:
        RandomOptimizer().serve(50051, flask_server_port)


if __name__ == "__main__":
    main()
