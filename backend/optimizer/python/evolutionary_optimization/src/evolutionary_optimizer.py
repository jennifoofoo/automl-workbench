"""
Module for EvolutionOptimizer class that implements an optimization service which provides a evolutional search for components.

Classes: 
    EvolutionOptimizer: This class is a subclass of OptimizationService and implements a evolution optimization algorithm 
    for optimization of Component Instance.

Methods:
    run: This method sets up the optimization process if no feedback is available. If feedback is available, it sets the feedback 
    and returns the last individual of the evolution process.
    get_component_instance: This method retrieves the current Component Instance from a file and returns it.
    setup: This method sets up the repository, creates a grammar, and starts a PonyThread.
    set_feedback: This method sets the feedback received from the Evaluator to the fitness function.
    getOptimizerConfig: This method returns the ConfigOptions with the current parameters of the optimizer.
    setOptimizerConfig: This method sets the optimizer parameters according to the given ConfigOptions.

Attributes:
    CONFIG: List of configurable parameters of the optimizer.
    repo: Repository instance used for optimization.
    _error_metric: Metric used for the evaluation of the fitness function.
    _grammar_file: Grammar file used for optimization.
    _fitness_function: Fitness function used for optimization.
    _dataset_train: Training dataset used for optimization.
    _dataset_test: Testing dataset used for optimization.
    """

from backend.optimizer.python.optimization_service import OptimizationService
from backend.optimizer.python.datastructures import ComponentInstance, Repository, Component
from db.interface_pb2 import ConfigOptions, SuccessReport, ConfigurableParameter, CategoricalDomain, CategoricalValue, Maximum, Minimum, emptyMessage
from pony_thread import PonyThread
from grammar_creation import start_grammar
import random
import re
from pathlib import Path
from typing import Any
from time import sleep
import json
import argparse


class EvolutionOptimizer(OptimizationService):
    """
    This class is a subclass of OptimizationService and implements a evolution optimization algorithm 
    for optimization of Component Instance.
    """
    CONFIG: list[ConfigurableParameter] = [
        ConfigurableParameter(name='CACHE',
                              boolVal=True,
                              catDomain=CategoricalDomain(catValues=[CategoricalValue(boolValue=True),
                                                                     CategoricalValue(boolValue=False)])),
        ConfigurableParameter(name='CODON_SIZE',
                              intValue=100000,
                              min=Minimum(intMin=0)),
        ConfigurableParameter(name='CROSSOVER',
                              stringval='variable_onepoint',
                              catDomain=CategoricalDomain(catValues=[CategoricalValue(stringValue='fixed_onepoint'),
                                                                     CategoricalValue(
                                                                         stringValue='fixed_twopoint'),
                                                                     CategoricalValue(
                                                                         stringValue='variable_onepoint'),
                                                                     CategoricalValue(stringValue='variable_twopoint')])),
        ConfigurableParameter(name='CROSSOVER_PROBABILITY',
                              doubleVal=0.75,
                              min=Minimum(doubleMin=0.0),
                              max=Maximum(doubleMax=1.0)),
        ConfigurableParameter(name='DEBUG',
                              boolVal=False,
                              catDomain=CategoricalDomain(catValues=[CategoricalValue(boolValue=True),
                                                                     CategoricalValue(boolValue=False)])),
        ConfigurableParameter(name='GENERATIONS',
                              intValue=50,
                              min=Minimum(intMin=0)),
        ConfigurableParameter(name='MAX_GENOME_LENGTH',
                              intValue=500,
                              min=Minimum(intMin=0)),
        # ConfigurableParameter(name='GRAMMAR_FILE',
        #                       stringval='searchspace.bnf',
        #                       catDomain=CategoricalDomain(catValues=[CategoricalValue(stringValue='searchspace.bnf')])),
        ConfigurableParameter(name='INITIALISATION',
                              stringval='PI_grow',
                              catDomain=CategoricalDomain(catValues=[CategoricalValue(stringValue='uniform_genome'),
                                                                     CategoricalValue(
                                                                         stringValue='rvd'),
                                                                     CategoricalValue(
                                                                         stringValue='uniform_tree'),
                                                                     CategoricalValue(
                                                                         stringValue='rhh'),
                                                                     CategoricalValue(stringValue='PI_grow')])),
        ConfigurableParameter(name='INVALID_SELECTION',
                              boolVal=False,
                              catDomain=CategoricalDomain(catValues=[CategoricalValue(boolValue=True),
                                                                     CategoricalValue(boolValue=False)])),
        ConfigurableParameter(name='MAX_INIT_TREE_DEPTH',
                              intValue=10,
                              min=Minimum(intMin=0)),
        ConfigurableParameter(name='MAX_TREE_DEPTH',
                              intValue=17,
                              min=Minimum(intMin=0)),
        ConfigurableParameter(name='MUTATION',
                              stringval='int_flip_per_codon',
                              catDomain=CategoricalDomain(catValues=[CategoricalValue(stringValue='int_flip_per_codon'),
                                                                     CategoricalValue(
                                                                         stringValue='int_flip_per_ind'),
                                                                     CategoricalValue(stringValue='subtree')])),
        ConfigurableParameter(name='POPULATION_SIZE',
                              intValue=500,
                              min=Minimum(intMin=0)),
        ConfigurableParameter(name='REPLACEMENT',
                              stringval='generational',
                              catDomain=CategoricalDomain(catValues=[CategoricalValue(stringValue='generational'),
                                                                     CategoricalValue(
                                                                         stringValue='steady_state'),
                                                                     CategoricalValue(stringValue='nsga2_replacement')])),
        ConfigurableParameter(name='SELECTION',
                              stringval='tournament',
                              catDomain=CategoricalDomain(catValues=[CategoricalValue(stringValue='tournament'),
                                                                     CategoricalValue(
                                                                         stringValue='truncation'),
                                                                     CategoricalValue(stringValue='nsga2_selection')])),
        ConfigurableParameter(name='TOURNAMENT_SIZE',
                              intValue=500,
                              min=Minimum(intMin=0)),
        ConfigurableParameter(name='VERBOSE',
                              boolVal=False,
                              catDomain=CategoricalDomain(catValues=[CategoricalValue(boolValue=True),
                                                                     CategoricalValue(boolValue=False)]))
    ]

    def __init__(self, repo: Repository = None) -> None:
        """
        Initialize the class with given repository.

        :param repo: Repository to be associated with the class.
        :type repo: Repository
        """
        self.repo: Repository = repo
        self._error_metric = 'f1_score'
        self._grammar_file = 'searchspace.bnf'
        self._fitness_function = 'sep_ff'
        self._dataset_train = 'Banknote/Train.csv'
        self._dataset_test = 'Banknote/Test.csv'
        super().__init__()

    def run(self) -> list[str]:
        """
        This function is used to run the evaluation process.

        :return: A list of strings, each string representing the json representation of an evaluated component.
        :rtype: list[str]
        """
        if self.feedback is None:
            self.setup()
        else:
            # Should be available after the first run
            self.set_feedback()

        last_individual = self.get_component_instance()
        print("Individual to be evaluated:", last_individual, "\n\n\n")
        component_json = last_individual.json()
        return [component_json]

    def get_component_instance(self):
        """
        Retrieve a valid `ComponentInstance` object.

        The method continuously checks the contents of the file located at 
        fitness/comp_inst.json and waits until it finds a valid ComponentInstance
        encoded in the file. If a valid ComponentInstance is found, 
        it is returned and the file is updated to contain "None".
        
        :return: A valid ComponentInstance object.
        """
        content = False
        while True:
            with open(Path('fitness/comp_inst.json')) as json_file:
                loaded_str = json.load(json_file)
                print("Current component instance:", loaded_str)
                if loaded_str != "None":
                    comp_inst_recieved = ComponentInstance.parse_file(
                        'fitness/comp_inst.json')
                    print("Component Instance is valid:", comp_inst_recieved)
                    content = True
                else:
                    print("Get Component Instance is waiting...")
            if content:
                with open(Path('fitness/comp_inst.json'), 'w') as json_file:
                    json.dump("None", json_file)
                return comp_inst_recieved
            sleep(1)

    def setup(self):
        """
        Sets up the environment for the optimization process.

        This method performs the following steps:
        1. Reads in the repository from the given index path.
        2. Saves the repository path to a JSON file.
        3. Generates the grammar file for the search space using the parsed repository and the default grammar file.
        4. Starts the Pony Thread for running the optimization process.
        """
        # Read in the repository
        self.index_path = Path("../../../../" + str(self.index_path))
        self.repo = Repository.parse_file(self.index_path)
        with open(Path('fitness/sep_repo.json'), 'w') as json_file:
            json.dump(str(self.index_path), json_file)

        # Create grammar
        path = Path(__file__).parent.parent / "grammars/searchspace.bnf"
        with open(path, 'r+') as bnf_file:
            bnf_file.truncate(0)
        start_grammar(self.label, self.repo)
        print("finished creating grammar")

        # Start Pony Thread
        pony_thread = PonyThread()
        pony_thread.start()

    def set_feedback(self, metric_name: str = None):
        """
        Set the feedback from Evaluator to the fitness class.

        :param metric_name: The name of the metric to be used for evaluating the performance of the candidate solution.
        :type metric_name: str, optional
        """
        # Get feedback for a specific candidate
        scores = self.feedback.report[0].function
        specific_feedback = [
            score.result for score in scores if score.name == self.optimization_function]

        # Can be trown away if assured by Evaluator
        if specific_feedback == []:
            raise IndexError(
                "There is no fitting score in EvaluationReport for given errorfunction!")

        # Save score in to file
        specific_score = specific_feedback[0]
        with open(Path('fitness/sep_feedback.json'), 'w') as json_file:
            json.dump(specific_score, json_file)

    def getOptimizerConfig(self, request: emptyMessage = None, context=None) -> ConfigOptions:
        """
        Returns the config options for the optimizer.

        :param request: An empty message request to trigger the method.
        :type request: emptyMessage
        :param context: The context in which the method is called.
        :type context: (optional)

        :return: ConfigOptions object containing the parameters of the optimizer.
        :rtype: ConfigOptions
        """
        return ConfigOptions(parameters=self.CONFIG)

    def setOptimizerConfig(self, request: ConfigOptions, context=None) -> SuccessReport:
        """
        Update the optimizer configuration based on the parameters received from the frontend. 
        Writes the updated parameters to a file.

        :param request: A ConfigOptions object containing the updated parameters 
        :param context: The context of the request
        :return: A SuccessReport indicating if the update was successful or not
        """
        self.CONFIG = request.parameters

        # TODO: Create parameter file with all the given parameters
        path = Path(__file__).parent.parent / \
            "parameters/sep_classification.txt"

        def add_line_to_param_file(name, val): return f"{name:30}: {val}\n"

        with open(path, 'w') as param_file:
            param_content: str = ''

            # Add all parameter that are set by the frontend
            try:  # try is probably unneccesary
                for set_param in self.CONFIG:
                    param_name = set_param.name
                    if set_param.HasField('intValue'):
                        param_val = set_param.intValue
                    elif set_param.HasField('doubleVal'):
                        param_val = set_param.doubleVal
                    elif set_param.HasField('boolVal'):
                        param_val = set_param.boolVal
                    elif set_param.HasField('stringval'):
                        param_val = set_param.stringval
                    else:
                        return SuccessReport(success=False)
                    param_content += add_line_to_param_file(
                        param_name, param_val)

            except AttributeError:
                return SuccessReport(success=False)

            # Add all the parameters that are not set by the frontend
            for unset_param_name, unset_param_val in self.unset_params().items():
                param_content += add_line_to_param_file(
                    unset_param_name, unset_param_val)

            param_file.write(param_content)

        return SuccessReport(success=True)

    def unset_params(self) -> dict[str, Any]:
        """
        Retrieve the parameters that have not been set by the frontend and their default values.

        :return: A dictionary containing the unset parameters and their default values.
        :rtype: dict[str, Any]
        """
        return {
            'ERROR_METRIC': self._error_metric,
            'GRAMMAR_FILE': self._grammar_file,
            'FITNESS_FUNCTION': self._fitness_function,
            'DATASET_TRAIN': self._dataset_train,
            'DATASET_TEST': self._dataset_test
        }

    def convert(self, phenotype: str) -> ComponentInstance:
        """
        1. Splits the phenotype and generates a ComponentInstance from the obtained component name
        2. Adds the parameter values to the ComponentInstance
        3. Splits the required interfaces of the phenotype further and adds the required Interfaces as
           ComponentInstances to the ComponentInstance of the searched component
        4. Returns the ComponentInstance assembled from the information of the phenotype
        """
        split_phenotype = self._get_split_phenotype(phenotype)
        comp_name = split_phenotype[0].split(": ")[1]
        component = self._get_component(self.repo, comp_name)
        # store all components as component instances
        comp_instance = component.create_component_instance({}, {})
        pheno_parts = [split_phenotype[i]
                       for i in range(2, len(split_phenotype))]

        pheno_parameters = [par.split(':') for par in pheno_parts]
        converted_pheno_list = self._get_converted_pheno_param(
            pheno_parameters)
        for param in comp_instance.component.parameters:
            for pheno_param in converted_pheno_list:
                if param.name == pheno_param[0]:
                    comp_instance.parameterValues[param.name] = pheno_param[1]

        comp_requ = split_phenotype[1]
        initial_comp_instance = self._get_requiredInterfaces(
            self.repo, comp_instance, comp_requ)
        return initial_comp_instance

    def _get_split_phenotype(self, phenotype: str) -> list:
        """Splits the phenotype into its components name, requiredInterfaces and parameters"""
        phenotype = phenotype[1:]
        phenotype = phenotype[:-1]

        pheno_list = self._split_phenotype_part(phenotype, '[', ']')
        pheno_list = [part.strip() for part in pheno_list]

        return pheno_list

    def _split_phenotype_part(self, phenotype_part: str, clamp_on: str, clamp_off) -> list:
        """Returns a list of strings split only by the outermost parentheses passed to it"""
        first = 0
        more = 0
        string = ""
        liste = list()
        for i in phenotype_part:

            if i == clamp_on:
                if first == 0:
                    first = 1
                else:
                    more += 1
                    string += i

            elif i == clamp_off:
                if more == 0:
                    liste.append(string)
                    string = ""
                    first = 0

                else:
                    more -= 1
                    string += i
            else:
                string += i

        return liste

    def _get_component(self, repo, comp_name) -> Component:
        for comp in repo.components:
            if comp.name == comp_name:
                component = comp
                break
        return component

    def _get_requiredInterfaces(self, repo: Repository, comp_instance: ComponentInstance, comp_requ: list) -> ComponentInstance:
        """
        1. Splits the phenotype string of the required Interfaces
        2. Converts the required interfaces into component instances
        3. Adds the parameter values to the component instance of the required interface
        4. Adds the component instance of the required interface to the component instance of the required interface
        5. If the required interface has required interfaces the process is repeated recursively
        """

        # splits all required interfaces and save them in a list
        requ_parts = self._split_phenotype_part(comp_requ, '(', ')')
        required_components_list = list()
        for requ in requ_parts:
            required_int = requ.split(";", 1)
            if required_int[0].startswith('required:  '):
                prefix = 'required:  '
                required_int[0] = required_int[0].removeprefix(prefix)
            required_int[0] = required_int[0].lstrip()
            required_components_list.append((required_int))

        for required in comp_instance.component.requiredInterface:
            for re in required_components_list:
                if required['id'] == re[0]:
                    liste = self._get_split_phenotype(re[1])
                    comp_requ = liste[1]
                    comp_name = liste[0].split(": ")[1]
                    component_re = self._get_component(repo, comp_name)
                    # store all components as component instances
                    comp_instance_re = component_re.create_component_instance({}, {
                    })
                    pheno_parts = [liste[i] for i in range(2, len(liste))]
                    pheno_parameters = [par.split(':') for par in pheno_parts]
                    converted_pheno_list = self._get_converted_pheno_param(
                        pheno_parameters)

                    # store the paramter values of the required interface in the component instance
                    for param in comp_instance_re.component.parameters:
                        for pheno_param in converted_pheno_list:
                            if param.name == pheno_param[0]:
                                comp_instance_re.parameterValues[param.name] = pheno_param[1]
                    # store the required Interface in the ComponentInstance and perform recursion if necessary
                    comp_instance.satisfactionOfRequiredInterfaces[required['id']] = (
                        self._get_requiredInterfaces(repo, comp_instance_re, comp_requ))

        return comp_instance

    def _get_converted_components(self, all_components: list) -> list:
        '''
        All required parameters of the components are stored in dictionaries. The dictionarys are stored in the all_converted_components
        '''

        all_converted_components = list()
        for component in all_components:
            pheno_parts = re.findall('\[(.*?)\]', component)
            pheno_parameters = [par.split(':') for par in pheno_parts]

            converted_pheno_list = self._get_converted_pheno_param(
                pheno_parameters)
            comp_dict = {sublist[0]: sublist[1]
                         for sublist in converted_pheno_list}
            # required components as dict
            requ_parts = re.findall('\((.*?)\)', comp_dict['required'])
            required_dict = dict()
            for part in requ_parts:
                requ = part.split("; ")
                if requ != ['']:
                    required_dict[requ[0]] = requ[1]

            comp_dict['required'] = required_dict
            all_converted_components.append(comp_dict)

        return all_converted_components

    def _get_converted_pheno_param(self, pheno_parameters: list) -> list:
        """
        Converts the parameter values from strings to the correct types
        """
        converted_pheno_param = []
        for pheno_names in pheno_parameters:
            # remove doctrinal mark on the left
            pheno_value = [par.lstrip() for par in pheno_names]

            for i in range(0, len(pheno_value)):
                # convert number strings to floats
                if pheno_value[i].replace('.', '', 1).isdigit():
                    pheno_value[i] = float(pheno_value[i])

                # calculate the value of parameters with random value
                elif pheno_value[i].startswith('random.randint'):
                    lower_range, higher_range = self._get_value_range(
                        pheno_value[i], int)
                    pheno_value[i] = random.randint(lower_range, higher_range)

                elif pheno_value[i].startswith('random.uniform'):
                    lower_range, higher_range = self._get_value_range(
                        pheno_value[i], float)
                    pheno_value[i] = random.uniform(lower_range, higher_range)

            converted_pheno_param.append(pheno_value)
        return converted_pheno_param

    def _get_value_range(self, pheno_value: str, val_type: type) -> int | float:
        range_val = re.findall('\((.*?)\)', pheno_value)
        range_val = range_val[0].split(',')
        lower_range = val_type(range_val[0])
        higher_range = val_type(range_val[1])
        return lower_range, higher_range


# Comments for debugging
# def main():
#     INDEX_PATH = Path("../../../../db/data/sklearn-classification.json")
#     evolutionary_opt = EvolutionOptimizer()
#     evolutionary_opt.index_path = INDEX_PATH
#     evolutionary_opt.label = "EnsembleClassifier"
#     for i in range(10 * 10):
#         print("RUN:", i)
#         evolutionary_opt.run(INDEX_PATH, "EnsembleClassifier")

# if __name__ == '__main__':
#     main()


parser = argparse.ArgumentParser(description='connects to flask server port')
parser.add_argument('--flask_server_port', '--fsp', type=str, help='enter flask-server port or use the default port by not using this argument', default='50050')
parser.add_argument('--start_with_standard_port', '--sp', help='Use the standard_port', action='store_true')
args = parser.parse_args()
flask_server_port = args.flask_server_port
start_with_standard_port = args.start_with_standard_port


def main():
    if not start_with_standard_port:
        EvolutionOptimizer().start_optimizer_servicer(flask_server_port)
    else:
        EvolutionOptimizer().serve(50051, flask_server_port)


if __name__ == "__main__":
    main()
