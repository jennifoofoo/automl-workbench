import logging
import time, argparse
from db.interface_pb2 import ConfigOptions, EvaluationReport, SuccessReport, ConfigurableParameter, NumericalValue, CategoricalDomain, emptyMessage
from backend.controller.python.controller_service import ControllerService, ControllerResponseError
from backend.optimizer.python.datastructures import check_valid_config_change

"""
BasicController is simple Controller that just forwards candidates from Optimizer to Evaluator 
without changing or evaluating given candidates. 
The BasicController-Class inherits from ControllerService like all Controllers( eg. Hyperband) do. It receives dynamic port and stubs from the parent class. 
If the dynamic post fails, it runs on standard local port 50053.
BasicController has 2 different configurations: iterative and timed. 
Iterative BasicController executes SingleRun()-Method as many times as specified in config(number_of_iterations).
Timed BasicController executes SingleRun()-Method as long(in minutes) as specified in config(time in minutes).
"""

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class BasicController (ControllerService):
    """
    A list of configurable parameters
    with an identifying name, an initial default value, and an optional domain
    (for example min and/or max for numerical parameters,
    or a list for categorical parameters)
    """

    # genetic optimizer calculate number_of_iterations = (population_size / number_of_candidates) * generations
    config = [
            ConfigurableParameter(name="number_of_candidates", nonSetParameter=emptyMessage(), paramType=ConfigurableParameter.INTEGER, min=NumericalValue(intValue=1)),#default 20
            ConfigurableParameter(name="share_of_training_instances", nonSetParameter=emptyMessage(),
                                  paramType=ConfigurableParameter.DOUBLE, min=NumericalValue(doubleValue=0.0),#default 0.7
                                  max=NumericalValue(doubleValue=1.0)),
            ConfigurableParameter(name="timed_or_iterative", nonSetParameter=emptyMessage(),
                                  paramType=ConfigurableParameter.CATEGORICAL,
                                  catDomain=CategoricalDomain(catValues=[
                                            "iterative", "timed"#default iterative
                                  ])),
            ConfigurableParameter(name="number_of_iterations", nonSetParameter = emptyMessage(), paramType=ConfigurableParameter.INTEGER,
                              min=NumericalValue(intValue=1)), #default 3
            ConfigurableParameter(name="time_in_minutes", nonSetParameter=emptyMessage(),
                              paramType=ConfigurableParameter.DOUBLE, min=NumericalValue(doubleValue=1)) #default 1
        ]
    evaluated_candidates = None

    def singleRun(self, run_id: float = 0.0) -> EvaluationReport:
        """Receives candidates from Optimizer, gives each candidate a shareOfTrainingInstances("budget"),
            sends Candidates to Evaluator, gets response from Evaluator.
        """
        logging.info(self.config[0].intValue)
        logging.info(self.evaluated_candidates)
        optimizer_response = self.receive_candidates(self.config[0].intValue, self.evaluated_candidates)
        candidate_list = optimizer_response.candidate
        for c in candidate_list:
            c.shareOfTrainingInstances = self.config[1].doubleVal
        self.evaluated_candidates = self.receive_evaluations(optimizer_response)
        return self.evaluated_candidates
    
    def run(self, run_id: float = time.time()) -> EvaluationReport:
        """runs singleRun function as many times/as long as specified in config"""
        print('RUNNING')
        self.evaluated_candidates = None
        if self.config[2].stringval == "iterative":
            aggregated_reports =  self.run_iterative(run_id)
            logging.info("aggregated end returns")
            logging.info(aggregated_reports)
            return self.run_iterative(run_id)
        else:

            return self.run_timed(run_id)
        

    def run_iterative(self, run_id: float = time.time()) -> EvaluationReport:
        aggregated_report = EvaluationReport(report=[])
        for _ in range(self.config[3].intValue):
            report = self.singleRun(run_id)
            aggregated_report.report.extend(report.report)
        logging.info("aggregated report in iterarive run")
        logging.info(aggregated_report)

        return aggregated_report

    def run_timed(self, run_id: float = time.time()) -> EvaluationReport:
        endtime = time.time() + 60.0 * self.config[3].intValue
        aggregated_report = EvaluationReport(report=[])

        while time.time() < endtime:
            report = self.singleRun(run_id)
            aggregated_report.report.extend(report.report)
        return aggregated_report

    def getControllerConfig(self, request: emptyMessage, context=None) -> ConfigOptions:
        """Gets config of a controller as grpc-Object.
        Returns:
            ConfigOptions: config in form of grpc. 
            The content of the config is saved in "parameters"-value
        """
        config_options = ConfigOptions(parameters=self.config)
        return config_options

    def setControllerConfig(self, request: ConfigurableParameter, context=None)->SuccessReport:
        """Sets config parameters in grpc object.
        Returns:
            Success Report
        """
        success, desc = check_valid_config_change(request, self.config)
        if not success:
            return SuccessReport(success=success, errorDescription=desc, updatedConfigOptions=ConfigOptions(parameters=self.config))
        timed_or_iterative = ''
        for i, parameter in enumerate(self.config):
            paramName = parameter.name
            if paramName == request.name:
                self.config[i] = request
            if paramName == "timed_or_iterative" and self.config[i].WhichOneof("value") != "nonSetParameter":
                timed_or_iterative = self.config[i].stringval
            elif paramName == "number_of_iterations" and self.config[i].WhichOneof("value") != "nonSetParameter":
                timed_or_iterative = "iterative"
            elif paramName == "time_in_minutes" and self.config[i].WhichOneof("value") != "nonSetParameter":
                timed_or_iterative = "timed"

        self.updateConfig(timed_or_iterative)
        return SuccessReport(success=True, updatedConfigOptions=ConfigOptions(parameters=self.config))

    def updateConfig(self, timed_or_iterative):
        config = []
        if timed_or_iterative == "iterative":
            iterations = False
            for i, parameter in enumerate(self.config):
                match parameter.name:
                    case "number_of_candidates":
                        config.append(parameter)
                    case "number_of_iterations":
                        config.append(parameter)
                    case "share_of_training_instances":
                        config.append(parameter)
                    case "timed_or_iterative":
                        if parameter.WhichOneof("value") == "nonSetParameter":
                            config.append(ConfigurableParameter(name="timed_or_iterative", nonSetParameter=emptyMessage(),
                                                                paramType=ConfigurableParameter.CATEGORICAL,
                                                                catDomain=CategoricalDomain(catValues=[
                                                                    "iterative"
                                                                ])))
                        else:
                            config.append(parameter)
        elif timed_or_iterative == "timed":
            time_in_minutes = False
            for i, parameter in enumerate(self.config):
                match parameter.name:
                    case "number_of_candidates":
                        config.append(parameter)
                    case "number_of_iterations":
                        print("no number iterations")
                    case "share_of_training_instances":
                        config.append(parameter)
                    case "time_in_minutes":
                        config.append(parameter)
                    case "timed_or_iterative":
                        if parameter.WhichOneof("value") == "nonSetParameter":
                            config.append(ConfigurableParameter(name="timed_or_iterative", nonSetParameter=emptyMessage(),
                                                                paramType=ConfigurableParameter.CATEGORICAL,
                                                                catDomain=CategoricalDomain(catValues=[
                                                                    "timed"
                                                                ])))
                        else:
                            config.append(parameter)
        else:
            for i, parameter in enumerate(self.config):
                match parameter.name:
                    case "number_of_candidates":
                        config.append(parameter)
                    case "share_of_training_instances":
                        config.append(parameter)
            config = config + [
                ConfigurableParameter(name="timed_or_iterative", nonSetParameter=emptyMessage(),
                                      paramType=ConfigurableParameter.CATEGORICAL,
                                      catDomain=CategoricalDomain(catValues=[
                                          "iterative", "timed"#default iterative
                                      ])),
                ConfigurableParameter(name="number_of_iterations", nonSetParameter=emptyMessage(), paramType=ConfigurableParameter.INTEGER,
                                      min=NumericalValue(intValue=1)),
                ConfigurableParameter(name="time_in_minutes", nonSetParameter=emptyMessage(),
                                      paramType=ConfigurableParameter.DOUBLE, min=NumericalValue(doubleValue=1)), #default 1
            ]
        self.config = config

    def resetControllerConfig(self, request, context=None) -> ConfigOptions:
        self.config = [
            ConfigurableParameter(name="number_of_candidates", nonSetParameter=emptyMessage(), paramType=ConfigurableParameter.INTEGER, min=NumericalValue(intValue=1)),#default 20
            ConfigurableParameter(name="share_of_training_instances", nonSetParameter=emptyMessage(),
                                  paramType=ConfigurableParameter.DOUBLE, min=NumericalValue(doubleValue=0.0),#default 0.7
                                  max=NumericalValue(doubleValue=1.0)),
            ConfigurableParameter(name="timed_or_iterative", nonSetParameter=emptyMessage(),
                                  paramType=ConfigurableParameter.CATEGORICAL,
                                  catDomain=CategoricalDomain(catValues=[
                                      "iterative", "timed"#default iterative
                                  ])),
            ConfigurableParameter(name="number_of_iterations", nonSetParameter=emptyMessage(), paramType=ConfigurableParameter.INTEGER,
                                  min=NumericalValue(intValue=1)), #default 3
            ConfigurableParameter(name="time_in_minutes", nonSetParameter=emptyMessage(),
                                  paramType=ConfigurableParameter.DOUBLE, min=NumericalValue(doubleValue=1)) #default 1
        ]
        return ConfigOptions(parameters=self.config)




def main():
    parser = argparse.ArgumentParser(description= 'connect to flask_server')
    parser.add_argument('--flask_server_port', '--fsp', default='50050', type = str, help='enter flask-server port or use the default port by not using this argument')
    parser.add_argument('--start_with_standard_port', '--sp', help='Use the standard_port', action='store_true')
    args = parser.parse_args()
    flask_server_port = args.flask_server_port
    start_with_standard_port = args.start_with_standard_port

    """ Starts BasicController on a dynamic or on the standard local port 50053.
    """
    if not start_with_standard_port:
        BasicController().start_controller_servicer(flask_server_port)
    else:
        BasicController().serve(port=50053, flask_server_port=flask_server_port)


if __name__ == "__main__":
    main()
