import json
import logging
import random

import pydantic
from ConfigSpace import ConfigurationSpace, Configuration
from amltk import Metric, Trial

from amltk.optimization.optimizers.smac import SMACOptimizer
from smac.runhistory import TrialInfo

from backend.optimizer.python.smac_optimizer import repo_to_configspace_translator
from backend.optimizer.python.datastructures import Repository, ComponentInstance
from backend.optimizer.python import datastructures
from backend.optimizer.python.optimization_service import OptimizationService
from backend.optimizer.python.smac_optimizer.repo_to_configspace_translator import RepoToConfigspaceTranslator, \
    InvalidSearchSpaceForSmacException
from db.interface_pb2 import emptyMessage, ConfigOptions, ConfigurableParameter, SuccessReport, EvaluationData, \
    Candidates, CandidateRequest, Candidate, SetUpRequest
import grpc
import sys
import argparse


class CompletedExporationException(Exception):
    pass

class SmacOptimizer(OptimizationService):

    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
    logger = logging.getLogger(__name__)
    
    """
    """
    initialized = False
    repo: Repository
    configuration_space: ConfigurationSpace
    non_defined_evaluation_result = sys.maxsize
    candidate_info = {}
    label_repositories = {}
    delimiter = repo_to_configspace_translator.delimiter
    smac = SMACOptimizer
    dict_for_alternative_parameter_names = {}

    #takes a smac configuration and turns it into the needed format
    def __init__(self):
        super().__init__()
        #key has to be the same as the parametername
        self.config = {
            "name" : ConfigurableParameter(name="name", paramType=ConfigurableParameter.STRING, nonSetParameter=emptyMessage())
        }

    def setUp(self, request: SetUpRequest, context= None) -> SuccessReport:
        super().setUp(request=request, context=context)
        try:
            self.init()
            return SuccessReport(success=True)
        except InvalidSearchSpaceForSmacException as e:
            return SuccessReport(success=False, errorDescription=e.message)
        except datastructures.InvalidSearchSpaceSyntaxError as e:
            return SuccessReport(success=False, errorDescription=e.message)

    def init(self):
        self.init_config_space()
        self.create_smac()
        self.initialized = True

    def init_config_space(self):
        self.repo = Repository.parse_strings(self.stringSearchSpace, self.searchSpaceName)
        self.configuration_space, self.dict_for_alternative_parameter_names = (
            RepoToConfigspaceTranslator().translate_repo_to_configspace(repository=self.repo, label=self.label))

    # recursive helper function for trial-info to component
    def _to_component(self, trial_info, component_name) -> ComponentInstance:
        component = self.repo.get_component_with_name(component_name)
        if component is None:
            # should not happen
            raise Exception("component not found in repo: " +component_name)
        component_instance = component.create_component_instance({}, {})
        if component.parameters:
            for parameter in component.parameters:
                try:
                    component_instance.parameterValues[parameter.name] = trial_info.config[component_name + self.delimiter + parameter.name]
                except KeyError:
                    if (component_name + self.delimiter + parameter.name) in self.dict_for_alternative_parameter_names:
                        for alternate_name in self.dict_for_alternative_parameter_names[component_name + self.delimiter + parameter.name]:
                            try:
                                # it might be a dependency parameter, see the translator for explanation
                                component_instance.parameterValues[parameter.name] = (
                                    trial_info.config)[alternate_name]
                                break
                            except KeyError:
                                # means it was a parameter with min equals max which was skipped
                                pass
        if component.requiredInterface:
            for required_interface in component.requiredInterface:
                component_instance.satisfactionOfRequiredInterfaces[required_interface['id']] \
                    = self._to_component(trial_info, trial_info.config[component_name+self.delimiter+required_interface['id']])
        return component_instance

    # takes a trial_info and turns it into a component instance
    def smac_info_to_component(self, trial_info) -> ComponentInstance:
        component_instantiation = self._to_component(trial_info, trial_info.config["root"])
        return component_instantiation

    # creates the smac instance.
    def create_smac(self):
        metrics_list= []
        for metric_name in self.optimization_functions:
            metrics_list.append(Metric(metric_name))
        self.smac = SMACOptimizer.create(space=self.configuration_space, metrics=metrics_list)
        self.metrics = metrics_list

    # asks smac for the candidates, returns a list of jsons
    def sample_candidates(self, number_of_candidates):
        candidates_list = []
        info_list = []
        for _ in range(number_of_candidates):
            try:
                info = self.smac.ask()
                candidates_list.append(self.smac_info_to_component(info).json())
                info_list.append(info)
            except StopIteration:
                return candidates_list, info_list
        return candidates_list, info_list

    # tells smac the evaluation
    def tell_smac_evaluation(self, evaluation_report):
        for i, evaluation_data in enumerate(evaluation_report.report):
            logging.info(evaluation_data)
            function_results={}
            if evaluation_data.candidate.id in self.candidate_info:
                info = self.candidate_info[evaluation_data.candidate.id]
            else:

                info = self.candidate_desc_to_smac_info(evaluation_data)
            for function in evaluation_data.function:
                # erstellen eines dict
                if function.name in self.optimization_functions:
                    if function.result != 'nan':
                        function_results[function.name] = function.result

            if evaluation_data.evaluationStatus != EvaluationData.status.SUCCESSFUL:
                report = info.fail()
                #if evaluation_data.evaluationStatus == EvaluationData.status.TIMEOUT: report = info.fail()
                #if evaluation_data.evaluationStatus == EvaluationData.status.CRASH_ONCONSTRUCTION: report = info.fail()
                #if evaluation_data.evaluationStatus == EvaluationData.status.CRASH_ONFIT: report = info.fail()
            else:
                logging.info("function results")
                logging.info(function)
                if function_results != {}:
                    report = info.success(**function_results)
                # in case none of the values reported back?
                else: report = info.fail()
            self.smac.tell(report)

    def candidate_desc_to_smac_info(self, evaluation_data):
        component_desc = evaluation_data.candidate.componentDescription
        # Mapping[str, str | float | int | None]
        value_mapping = {}
        component_desc = json.loads(component_desc)
        component_prefix = component_desc['component']['name']
        #component_desc = component_desc['component']
        value_mapping['root'] = component_prefix
        logging.info(component_desc)
        self._add_to_value_mapping(component_desc, component_prefix, value_mapping)
        logging.info(value_mapping)
        config = Configuration(configuration_space=self.configuration_space, values=value_mapping)
        seed = random.randint(0, 999999)
        trial_info = TrialInfo(config=config, seed=seed)
        # copies the trial process of smac
        info = Trial(
            config=config,
            info=trial_info,
            name=f"{evaluation_data.candidate.id}_{seed}_{None}_{None}",
            metrics=self.smac.metrics,
            bucket=self.smac.bucket,
            fidelities=None,
            summary={},
            exception=None,
            storage=set(),
            extras={}
        )
        return info

    # ich brauche eine trial info, das wäre super praktisch da zu wissen wie genau das aussieht gerade.
    def _add_to_value_mapping(self, component_desc, component_prefix, value_mapping): # put to component_name
        component = next((comp for comp in self.repo.components if comp.name == component_prefix), None)
        if not component:
            raise InvalidSearchSpaceForSmacException(f"the given component description does not match any component of the repo {component_desc}")
        for key, value in component_desc['parameterValues'].items():
            parameter = next((param for param in component.parameters if param.name == key), None)
            if not parameter:
                raise InvalidSearchSpaceForSmacException(f"the given component description does not match any component of the repo {component_desc}")
            logging.info(parameter)
            logging.info(key)
            if parameter.type == "int":
                value = int(value)
            if parameter.type == "double":
                value = float(value)
            if parameter.type == "cat" and key == "bootstrap":
                if value.lower() == "true":
                    value = 'True'
                elif value.lower() == "false":
                    value = 'False'
                else:
                    raise ValueError(f"Invalid value for bootstrap: {value}")
                
            if parameter.name == "max_features":
                value = 'sqrt'
        
            if not (hasattr(parameter, 'min') & hasattr(parameter, 'max')) or parameter.min != parameter.max:
                value_mapping[component_prefix+self.delimiter+key] = value
            
    
        for key, desc in component_desc['satisfactionOfRequiredInterfaces'].items():
            sub_component_name = desc['component']['name']
            value_mapping[component_prefix+self.delimiter+key] = sub_component_name
            self._add_to_value_mapping(desc, sub_component_name, value_mapping)

    # is called via rpc (overwritten method of parent-class), returns the candidate list.
    def run(self) -> Candidates:
        if not self.initialized:
            self.init()
        if self.feedback is not None:
            self.tell_smac_evaluation(self.feedback)
        json_candidates, info = self.sample_candidates(self.number_of_candidates)
        print("candidates:")
        candidates = Candidates()
        for i, candidate in enumerate(json_candidates):
            print(candidate)
            candidate_id = next(self.candidate_index)
            candidates.candidate.append(Candidate(componentDescription=candidate, id=candidate_id))
            self.candidate_info[candidate_id] = info[i]
        return candidates

    def requestCandidates(self, request: CandidateRequest, context=None) -> Candidates:
        """
        This method implements the microservice function requestCandidates. It must have the same name as the RPC defined in the protobuf file.

        :param request: An instance of the CandidateRequest class which contains information about the number of candidates, label, and optimization function.
        :param context: A parameter used to set the status code for the response.

        :returns: A list of Candidate objects, each of which contains a component description and an ID.

        :raises: An error with a status code of grpc.StatusCode.NOT_FOUND if the number of requested candidates is negative.
        """
        self.number_of_candidates = request.numberOfCandidates
        if request.HasField("evaluationReport"):
            self.feedback = request.evaluationReport
        else:
            self.feedback = None


        # Checks if input is valid.
        if self.number_of_candidates < 0:
            context.abort(grpc.StatusCode.NOT_FOUND,
                          "Can't request negative number of candidates!")

        # Get component description for every Candidate from the subclass Optimizer.
        candidates = self.run()
        return candidates

    def getOptimizerConfig(self, request: emptyMessage = None, context=None) -> ConfigOptions:
        configOptions = ConfigOptions()
        for key in self.config:
            configOptions.parameters.append(self.config[key])
        return configOptions

    def setOptimizerConfig(self, request: ConfigurableParameter, context=None) -> SuccessReport:
        if request.name in self.config.keys():
            self.config[request.name] = request
            return SuccessReport(success=True, updatedConfigOptions=self.getOptimizerConfig())
        else:
            return SuccessReport(success=False, updatedConfigOptions=self.getOptimizerConfig(), errorDescription="not a config option")

    def resetOptimizerConfig(self, request: emptyMessage, context=None) ->ConfigOptions:
        self.config = {
            "name" : ConfigurableParameter(name="name", paramType=ConfigurableParameter.STRING, nonSetParameter=emptyMessage())
        }
        return self.getOptimizerConfig()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='connect to flask_server')
    parser.add_argument('--flask_server_port', '--fsp', metavar='fsp', default=50050, type = str, help='enter flask-server port or use the default port by not using this argument')
    parser.add_argument('--start_with_standard_port', '--sp', help='Use the standard_port', action='store_true')
    args = parser.parse_args()
    flask_server_port = args.flask_server_port
    start_with_standard_port = args.start_with_standard_port
    if not start_with_standard_port:
        SmacOptimizer().start_optimizer_servicer(flask_server_port)
    else:
        SmacOptimizer().serve(50055, flask_server_port)



