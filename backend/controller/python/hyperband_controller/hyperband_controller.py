import time, math, argparse
from db.interface_pb2 import ConfigOptions, EvaluationData, SuccessReport, ConfigurableParameter, EvaluationReport, Candidates, emptyMessage, NumericalValue
from backend.controller.python.controller_service import ControllerService
from backend.optimizer.python.datastructures import check_valid_config_change


class HyperbandController (ControllerService):
    """ Class representing Hyperband Controller.

        Implements the Hyberband Algorithm. In this Implementation the Budget with is beeing allocated is the share of Training Instance.
        The basic idea is to allocate more resources to better candidates. 

        Details:
        Hyperband relies on two nested “for” loops. 
        The outer loop iterates from s max  to 0 and runs a successive halving procedure each time. 
        The successive halving inner loop, called a iteration, iterates s times. It starts with n models running with a budget r, 
        and at each loop, the number of models is reduced by Eta while the same factor increases the budget.
        
        Hyperband requires two inputs:
        (1) R, the maximum amount of resource that can be allocated to a single configuration, and 
        (2) Eta, an input that controls the proportion of configurations discarded in each round of SuccessiveHalving.

        Eta is the factor of models eliminated at each bracket. For example, in the original successive halving procedure where Eta =2, one could start with 64 models, keep the best 32 models after the first bracket, then the best 16 models, and so on.
        n is the number of models considered at each loop.
        ni is the number of models used at iteration i.
        k is the number of models kept from one iteration to the other.
        r is the amount of resource.
        ri is amout of allocated resource in iteration i.

        For more Information see https://blog.dataiku.com/a-slightly-better-budget-allocation-for-hyperband 
    
    """
    
    
    """
    A list of configurable parameters
    with an indentifying name, an initial default value, and an optional domain
    (for example min and/or max for numerical parameters, or a list for categorical parameters)
    """
    config = [

        ConfigurableParameter(name="Total Number of Training instances", paramType=ConfigurableParameter.INTEGER,
                              nonSetParameter=emptyMessage(), min=NumericalValue(intValue=1)),#default 81
        ConfigurableParameter(name="Eta (controls the proportion of configurations discarded in each round)",
                              paramType=ConfigurableParameter.INTEGER, nonSetParameter=emptyMessage(),
                              min=NumericalValue(intValue=2),#default 2
                              )
    ]

    def run(cls, run_id: float = time.time()) -> None:
        """Runs Hyberband Controller.
        """
        max_resources_per_single_config, Eta, total_resources, evaluator_response, max_iterations = cls.initHyperband()
        for iteration in max_iterations:
            print(iteration)
            n, r = cls.calculate_n_r(total_resources=total_resources, max_resources_per_single_config=max_resources_per_single_config, Eta=Eta, iteration=iteration)
            candidates = cls.receive_candidates(number_of_Candidates=n, feedback=evaluator_response)
            candidates.runId = run_id
            target_length = n     #sets target legth of evalution report
            brackets = [bracket for bracket in range(iteration+1)]
            # start Successive halving:
            for bracket in brackets:
                ri, k = cls.calculate_ri_k(n = n, r = r, Eta=Eta, bracket=bracket)
                for candidate in candidates.candidate:
                    candidate.shareOfTrainingInstances = ri / max_resources_per_single_config   #allocates budget
                evaluator_response = cls.receive_evaluations(candidates=candidates)
                evaluator_response = cls.clean_evaluation_report(evaluator_response=evaluator_response)
                evaluator_response = cls.request_missing_candidates(evaluator_response=evaluator_response, target_length=target_length, ri=ri, max_resources_per_single_config=max_resources_per_single_config, run_id=run_id)
                candidates = cls.calculate_top_k_candidates(evaluator_response=evaluator_response, k=k)
                target_length = k
        print("SUCCESS")

    def initHyperband(self):
        """Initalizes Hyperband Controller and returns the key paramaters"""
        max_resources_per_single_config = (self.config[0].intValue)
        Eta = (self.config[1].intValue)
        max_iterations = (math.floor(math.log(max_resources_per_single_config, Eta)))
        total_resources = (max_iterations+1)*max_resources_per_single_config
        evaluator_response = None
        max_iterations = [bracket for bracket in range(max_iterations+1)]
        max_iterations.reverse()
        return max_resources_per_single_config, Eta, total_resources, evaluator_response, max_iterations
    
    def request_missing_candidates(cls, evaluator_response, target_length, ri, max_resources_per_single_config, run_id):
        """ Calculated the difference between the target length and and the report length after cleaning the report. If there is a difference, new, missing Candidates are requested """
        difference = target_length - len(evaluator_response.report)
        while difference > 0:
            additional_cadidates_response = cls.receive_candidates(number_of_Candidates=difference, feedback=evaluator_response)
            for c in additional_cadidates_response.candidate:
                c.shareOfTrainingInstances =  ri / max_resources_per_single_config
            evaluator_response_addional_candidates = cls.receive_evaluations(candidates=additional_cadidates_response)
            additional_cadidates_response.runId = run_id
            evaluator_response.report.extend(evaluator_response_addional_candidates.report)
            evaluator_response = cls.clean_evaluation_report(evaluator_response=evaluator_response)
            difference = target_length - len(evaluator_response.report)
        return evaluator_response

    def calculate_n_r(self, total_resources, max_resources_per_single_config, Eta, iteration):
        """Calculates key parameters n and r"""
        n = int(math.ceil((total_resources/max_resources_per_single_config)*((Eta**iteration)/(iteration+1))))
        r = (max_resources_per_single_config * (Eta**(-iteration)))
        return n, r

    def calculate_ri_k(self, n, r,  Eta, bracket):
        """Calculates key parameter ri and k"""
        ni = (math.floor(n*(Eta**-bracket)))
        ri = (r*(Eta**bracket))
        k = (math.ceil(ni/Eta))
        return ri, k

    def calculate_top_k_candidates(cls, evaluator_response: EvaluationReport, k: int):
        """ Calculates the top k candidates and returns them, 
            in order to get evaluated in the next bracket 
            with new allocated share of training instances.
        """
        top_k = sorted(evaluator_response.report, key=lambda d: d.function[0].result, reverse=True)[:k]
        new_candidates = []
        for candidate in top_k:
            new_candidates.append(candidate.candidate)
        candidates = Candidates(candidate=(new_candidates))
        print("candidates")
        print(candidates)
        return candidates

    def clean_evaluation_report(self, evaluator_response: EvaluationReport):
        """ Deletes every candidate from the Evaluation report with invalid evaluation"""
        evaluator_response = EvaluationReport(report=[item for item in evaluator_response.report if item.evaluationStatus == EvaluationData.status.SUCCESSFUL])
        evaluator_response = EvaluationReport(report=[item for item in evaluator_response.report if not math.isnan(item.function[0].result)])
        return evaluator_response

    def getControllerConfig(self, request: emptyMessage, context=None) -> ConfigOptions:
        config_options = ConfigOptions(parameters=self.config)
        return config_options

    def setControllerConfig(self, request: ConfigurableParameter, context=None) -> SuccessReport:
        success, desc = check_valid_config_change(request, self.config)
        if not success:
            return SuccessReport(success=success, errorDescription=desc, updatedConfigOptions=ConfigOptions(parameters=self.config))

        for n, parameter in enumerate(self.config):
            if parameter.name == request.name:
                self.config[n] = request
                break
        """
        iterates over input parameter list and tries to match them to
        their counterparts in config via their name
        if a match is found, call a method to try and
        set that parameter to a new value
        if no match is found, return a message containing False
        """
        """for p in request.parameters:
            found_matching_parameter = False
            for c in self.config:
                if (p.name == c.name):
                    self.setConfigurableParameter(c, p)
                    found_matching_parameter = True
                    break
            if (not found_matching_parameter):
                return SuccessReport(success=False)"""
        return SuccessReport(success=True, updatedConfigOptions=ConfigOptions(parameters=self.config))

    def resetControllerConfig(self, request, context=None) -> ConfigOptions:
        self.config = [

            ConfigurableParameter(name="Total Number of Training instances", paramType=ConfigurableParameter.INTEGER,
                                  nonSetParameter=emptyMessage(), min=NumericalValue(intValue=1)),#default 81
            ConfigurableParameter(name="Eta (controls the proportion of configurations discarded in each round)",
                                  paramType=ConfigurableParameter.INTEGER, nonSetParameter=emptyMessage(),
                                  min=NumericalValue(intValue=2),#default 2
                                  )
        ]
        return ConfigOptions(parameters=self.config)

# todo unused method
'''
    def setConfigurableParameter(self, parameter_to_set, input_parameter) -> None:
        """
        NOT CURRENTLY IN USE
        Checks if the value of the input parameter is valid for this parameter
        and only sets it if true
        """
        value_is_in_domain = True
        if parameter_to_set.HasField("min"):
            if input_parameter.HasField("intValue"):
                if input_parameter.intValue < parameter_to_set.min.intMin:
                    value_is_in_domain = False
            elif input_parameter.HasField("doubleVal"):
                if input_parameter.doubleVal < parameter_to_set.min.doubleMin:
                    value_is_in_domain = False
        if parameter_to_set.HasField("max"):
            if input_parameter.HasField("intValue"):
                if input_parameter.intValue > parameter_to_set.max.intMax:
                    value_is_in_domain = False
            elif input_parameter.HasField("doubleVal"):
                if input_parameter.doubleVal > parameter_to_set.max.doubleMax:
                    value_is_in_domain = False
        """
        TODO: case for categorical parameters(string, bool)
        """
        if value_is_in_domain:
            if input_parameter.HasField("intValue"):
                parameter_to_set.intValue = input_parameter.intValue
            if input_parameter.HasField("doubleVal"):
                parameter_to_set.doubleVal = input_parameter.doubleVal
        else:
            print("Value not applicable to parameter")

'''


def main():
    parser = argparse.ArgumentParser(description= 'connect to flask_server')
    parser.add_argument('--flask_server_port', '--fsp', default='50050', type = str, help='enter flask-server port or use the default port by not using this argument')
    parser.add_argument('--start_with_standard_port', '--sp', help='Use the standard_port', action='store_true')
    args = parser.parse_args()
    flask_server_port = args.flask_server_port
    start_with_standard_port = args.start_with_standard_port

    if not start_with_standard_port:
        HyperbandController().start_controller_servicer(flask_server_port)
    else:
        HyperbandController().serve(port=50053, flask_server_port=flask_server_port)


if __name__ == "__main__":
    main()
