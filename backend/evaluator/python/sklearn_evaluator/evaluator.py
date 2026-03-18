import datetime
import logging
import os
from json import JSONDecodeError

from openml.exceptions import OpenMLServerException
from sklearn.datasets._openml import OpenMLError

from db.interface_pb2 import ConfigurableParameter, NumericalValue, CategoricalDomain, Candidate, Candidates, \
    EvaluationData, EvaluationReport, Function, emptyMessage
from backend.evaluator.python.sklearn_evaluator.dataencapsulation import DataStore, TargetFeature
import backend.evaluator.python.sklearn_evaluator.estimator_factory as estimator_factory
import json
import warnings
import numpy as np
from backend.evaluator.python.db_connection import MongoConnector
import time
import backend.evaluator.python.searchspace as sp
from backend.optimizer.python.datastructures import check_valid_config_change
from datetime import datetime

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class Evaluator:

    def __init__(self):
        self.run_id = 0.0
        warnings.filterwarnings('ignore', category=np.VisibleDeprecationWarning)
        warnings.filterwarnings('ignore', message="Warning: optional dependency `torch` is not available. - skipping import of NN models.")
        # get current path, join paths together.
        path_to_this_file = os.path.dirname(os.path.realpath(__file__))
        path_to_root = path_to_this_file+"/../../../../"
        with open(path_to_root+"db/data/scores/class_score_func.json", "r") as class_fun_file:
            class_funs = json.load(class_fun_file)
            self.class_optimization_functions = [*class_funs]
        with open(path_to_root+"db/data/scores/regression_score_func.json", "r") as reg_fun_file:
            reg_funs = json.load(reg_fun_file)
            self.reg_optimization_functions = [*reg_funs]
        self.optimization_functions = self.class_optimization_functions + self.reg_optimization_functions

        self.class_search_space_path = path_to_root+"db/data/sklearn-classification.json"
        self.reg_search_space_path = path_to_root+"db/data/sklearn-regression.json"
        self.class_search_space, self.class_labels = sp.getSearchSpace(self.class_search_space_path)
        self.reg_search_space, self.reg_labels = sp.getSearchSpace(self.reg_search_space_path)
        self.class_labels = list(self.class_labels)
        self.reg_labels = list(self.reg_labels)
        self.labels = self.class_labels+self.reg_labels

        self.config = self._get_non_set_config()
        self.data = None
        self.run_start_time = 0.0
        self.db = MongoConnector()

    def evaluateCandidates(self, candidates: Candidates) -> EvaluationReport:
        evaluation_report = EvaluationReport()
        if candidates.runId != self.run_id:
            self.run_start_time = time.time()
            self.run_id = candidates.runId
        for candidate in candidates.candidate:
            #print("CANDIDATE::", candidate)
            evaluation_report.report.append(self.evaluate(candidate))
        logging.info("eval report in evaluator")
        logging.info(evaluation_report)
        return evaluation_report

    def evaluate(self, candidate: Candidate) -> EvaluationData:
        evaluation_data = self.initialize_evaluation_data(candidate)

        # Start-Zeitstempel hinzufügen
        start_timestamp = datetime.now().isoformat()
        evaluation_data.startTime = start_timestamp
        
        if 0 > candidate.shareOfTrainingInstances or 1 < candidate.shareOfTrainingInstances:
            evaluation_data.evaluationStatus = EvaluationData.status.CRASH_ONCONSTRUCTION
            evaluation_data.errorDescription += (f"share of training instances={candidate.shareOfTrainingInstances} "
                                                 f"should be a float in the (0, 1) range")
            return evaluation_data
        try:
            estimator_description = json.loads(candidate.componentDescription)
        except JSONDecodeError as err:
            evaluation_data.evaluationStatus = EvaluationData.status.CRASH_ONCONSTRUCTION
            evaluation_data.errorDescription += f"the component description was not a json: \n{err}"
            return evaluation_data
        evaluate_startTime = time.time()
        try:
            estimator = estimator_factory.create_estimator_from_top_component(estimator_description)
            #print("Current Candidate with ID %d:" %(candidate.id))
            #print(estimator)
        except Exception as err:
            evaluation_data.evaluationStatus = EvaluationData.status.CRASH_ONCONSTRUCTION
            evaluation_data.errorDescription += str(err)
            print(evaluation_data.errorDescription)
            return evaluation_data
        if self.data.cross_val == 1:
            try:
                estimator.fit(*self.data.get_training_instances(candidate.shareOfTrainingInstances))
                evaluation_data.evaluationStatus = EvaluationData.status.SUCCESSFUL
            except Exception as err:
                evaluation_data.evaluationStatus = EvaluationData.status.CRASH_ONFIT
                evaluation_data.errorDescription += str(err)
                print(evaluation_data.errorDescription)
                return evaluation_data
            evaluation_data.function.extend(self.measure_scores(candidate, estimator))
        else:
            total_scores = {}
            for function_name in self.data.scores:
                total_scores[function_name] = 0
            iteration = 0
            for train_index, test_index in self.data.get_k_Fold_generator():
                iteration += 1
                try:
                    samples_train, samples_test, targets_train, targets_test = self.data.get_cross_val_instances(train_index, test_index, candidate.shareOfTrainingInstances)
                    estimator.fit(samples_train, targets_train)
                    evaluation_data.evaluationStatus = EvaluationData.status.SUCCESSFUL
                except Exception as err:
                    evaluation_data.evaluationStatus = EvaluationData.status.CRASH_ONFIT
                    evaluation_data.errorDescription += str(err)
                    print(evaluation_data.errorDescription)
                    return evaluation_data
                scores = self.crossval_measure_scores(estimator, samples_test, targets_test)
                for score in scores:
                    if score[1] == float('NaN') or total_scores[score[0]] == float('NaN'):
                        total_scores[score[0]] = float('NaN')
                    else:
                        total_scores[score[0]] += score[1]
            avg_scores = []
            for function_name in self.data.scores:
                result = total_scores[function_name] / iteration
                interface_function = Function(name=function_name, result=result)
                print(interface_function)
                avg_scores.append(interface_function)
            evaluation_data.function.extend(avg_scores)
        evaluate_endTime = time.time()
        evaluate_timeSpan = evaluate_endTime - evaluate_startTime
        self.db.insert(self.run_id, candidate, evaluation_data, self.run_start_time, evaluate_timeSpan, evaluate_endTime)
       # End-Zeitstempel hinzufügen
        if evaluation_data.evaluationStatus == EvaluationData.status.SUCCESSFUL:
            evaluation_data.endTime = datetime.now().isoformat()
        else:
            evaluation_data.endTime = ""  # oder ein spezieller Fehlerwert
        return evaluation_data
    

    def crossval_measure_scores(self, estimator, samples_test, targets_test):
        predict_proba = None
        if self.config['classification_or_regression'].stringval == 'CLASSIFICATION':
            try:
                predict_proba = estimator.predict_proba(samples_test)
                if self.data.is_binary_class_problem:
                    predict_proba = predict_proba[:, 1]
            except Exception as err:
                try:  # some predictors don't have predict_proba method
                    predict_proba = estimator.decision_function(samples_test)
                except Exception as err_2:
                    print('predict_proba Error:', err)
                    print('decision_function Error:', err_2)
        try:
            prediction = estimator.predict(samples_test)
        except Exception as err:
            print("predict error: ", err)
            prediction = None
        scores = []
        for function_name in self.data.scores:
            function = [function_name, 0.0]
            if function_name == 'sklearn.metrics.root_mean_squared_error':
                score_function = estimator_factory.get_obj_instance('sklearn.metrics.mean_squared_error')  # root_mean_squared_error = mean_squared_error with squared False
            else:
                score_function = estimator_factory.get_obj_instance(function_name)
            parameterValues_bound = estimator_factory.bind_parameters(self.data.scores[function_name], prediction, predict_proba, targets_test)
            try:
                result = score_function(**parameterValues_bound)
                if self.data.target_feature == TargetFeature.REGRESSION and function_name != 'sklearn.metrics.r2_score':
                    result = -1 * result
                function[1] = result
            except Exception as err:
                result = float('NaN')
                function[1] = result
                print(err)
            scores.append(function)
        return scores

    def measure_scores(self, candidate: Candidate, estimator):
        scores = []
        predict_proba = None
        if self.config['classification_or_regression'].stringval == 'CLASSIFICATION':
            try:
                predict_proba = estimator.predict_proba(self.data.get_test_samples(candidate.shareOfTrainingInstances))
                if self.data.is_binary_class_problem:
                    predict_proba = predict_proba[:, 1]
            except Exception as err:
                try:  # some predictors don't have predict_proba method
                    print('Hint: : some predictors do not have predict_proba method.')
                    print('predict_proba Error:', err)
                    predict_proba = estimator.decision_function(self.data.get_test_samples(candidate.shareOfTrainingInstances))
                except Exception as err_2:
                    print('predict_proba Error:', err)
                    print('decision_function Error:', err_2)

        try:
            prediction = estimator.predict(self.data.get_test_samples(candidate.shareOfTrainingInstances))
        except Exception as err:
            print("predict error: ", err)
            prediction = None
        print(self.data.scores)
        for function_name in self.data.scores:
            interface_function = Function(name=function_name, result=float(0.0))
            if function_name == 'sklearn.metrics.root_mean_squared_error':
                score_function = estimator_factory.get_obj_instance('sklearn.metrics.mean_squared_error')  # root_mean_squared_error = mean_squared_error with squared False
            else:
                score_function = estimator_factory.get_obj_instance(function_name)
            parameterValues_bound = estimator_factory.bind_parameters(self.data.scores[function_name], prediction, predict_proba, self.data.get_test_targets(candidate.shareOfTrainingInstances))
            try:
                result = score_function(**parameterValues_bound)
                if self.data.target_feature == TargetFeature.REGRESSION and function_name != 'sklearn.metrics.r2_score':
                    result = -1 * result
                interface_function.result = result
            except Exception as err:
                result = float('NaN')
                interface_function.result = result
                print(err)
            print(interface_function)
            scores.append(interface_function)
        return scores

    @staticmethod
    def initialize_evaluation_data(candidate):
        evaluation_data = EvaluationData()
        evaluation_data.candidate.CopyFrom(candidate)
        evaluation_data.id = candidate.id
        evaluation_data.evaluationStatus = EvaluationData.status.NOT_SPECIFIED
        evaluation_data.errorDescription = ""
        return evaluation_data

    def setEvaluatorConfig(self, configParam: ConfigurableParameter):
        """
        :param configParam: a interface_pb2.ConfigurableParameter object
        :return: success and errMsg
        """
        errors = 0
        errMsg = ""

        non_set_config = self._get_non_set_config()
        success, msg = check_valid_config_change(configParam, [non_set_config[key] for key in non_set_config.keys()])
        if not success:
            return success, msg

        (_wasErr, _errMsg) = self.setConfig(configParam)
        errors += _wasErr
        if _errMsg != "":
            errMsg = '\n' + _errMsg
        if errors != 0:
            success = False

        return success, errMsg

    def setConfig(self, configParameter: ConfigurableParameter):
        errors = 0, ''
        match configParameter.name:
            case 'train_size':
                errors = self.set_train_size(configParameter)
            case 'task_or_dataset':
                errors = self.set_task_or_dataset(configParameter)
            case "target_column ('default' for default)":
                errors = self.set_target_column(configParameter)
            case 'classification_or_regression':
                print("classification or regression")
                errors = self.set_classification_or_regression(configParameter)
            case 'k_fold_crossval (off if value is 1)':
                errors = self.set_k_fold_crossval(configParameter)
            case 'optimization_functions':
                errors = self.set_optimization_functions(configParameter)
            case 'label':
                errors = self.set_label(configParameter)
            case 'openml_id':
                errors = self.set_openml_id(configParameter)
            case _:
                print("error")
                errors = 1, "Could not set %s this is not a recognized config-option" %(configParameter.name)

        if self.config['train_size'].WhichOneof('value') != 'nonSetParameter' and self.config['task_or_dataset'].WhichOneof('value') != 'nonSetParameter' and self.config['target_column'].WhichOneof('value') != 'nonSetParameter' and self.config['classification_or_regression'].WhichOneof('value') != 'nonSetParameter' and self.config['k_fold_crossval'].WhichOneof('value') != 'nonSetParameter':
            if self.config["target_column"].stringval == "default":
                try:
                    self.data = DataStore(openML_ID=self.config['openml_id'].intValue,
                                          dataInput=self.config['task_or_dataset'].stringval,
                                          target_feature=self.config['classification_or_regression'].stringval,
                                          train_size=self.config['train_size'].doubleVal,
                                          cross_val=int(self.config['k_fold_crossval'].intValue))
                except (OpenMLError, OpenMLServerException, ValueError) as e:
                    errors = 1, f"OpenML has a problem with the task id: {e}"
                    self.config['openml_id'] = self._get_non_set_config()['openml_id']
            else:
                try:
                    self.data = DataStore(openML_ID=self.config['openml_id'].intValue,
                                  dataInput=self.config['task_or_dataset'].stringval,
                                  target_column=self.config['target_column'].stringval,
                                  target_feature=self.config['classification_or_regression'].stringval,
                                  train_size=self.config['train_size'].doubleVal,
                                  cross_val=int(self.config['k_fold_crossval'].intValue))
                except KeyError:
                    errors = 1, f"Could not find target_column {self.config['target_column'].stringval}"
                    self.config['target_column'] = self._get_non_set_config()['target_column']
                except (OpenMLError, OpenMLServerException) as e:
                    errors = 1, f"OpenML has a problem with the task id: {e}"
                    self.config['openml_id'] = self._get_non_set_config()['openml_id']
        return errors

    def set_optimization_functions(self, configParameter: ConfigurableParameter):
        error = 0
        error_msg = ''
        self.config["optimization_functions"].CopyFrom(configParameter)
        if configParameter.WhichOneof('value') == 'nonSetParameter':
            if self.config['label'].WhichOneof('value') == 'nonSetParameter' or (self.config['label'].stringval in self.reg_labels and self.config['label'].stringval in self.class_labels):
                if self.config['classification_or_regression'] == 'nonSetParameter':
                    self.config["label"].catDomain.ClearField("catValues")
                    self.config["label"].catDomain.catValues.extend(self.labels)
                    self.config["classification_or_regression"].catDomain.ClearField("catValues")
                    self.config["classification_or_regression"].catDomain.catValues.extend(['CLASSIFICATION', 'REGRESSION'])
                    self.config["optimization_functions"].catDomain.ClearField("catValues")
                    self.config["optimization_functions"].catDomain.catValues.extend(self.optimization_functions)
                else:
                    self.config["classification_or_regression"].catDomain.ClearField("catValues")
                    self.config["classification_or_regression"].catDomain.catValues.extend(['CLASSIFICATION', 'REGRESSION'])
            elif self.config['classification_or_regression'] == 'nonSetParameter':
                self.config["label"].catDomain.ClearField("catValues")
                self.config["label"].catDomain.catValues.extend(self.labels)
        elif configParameter.subSet.element[0] in self.reg_optimization_functions:
            self.config["label"].catDomain.ClearField("catValues")
            self.config["label"].catDomain.catValues.extend(self.reg_labels)
            self.config["classification_or_regression"].catDomain.ClearField("catValues")
            self.config["classification_or_regression"].catDomain.catValues.extend(['REGRESSION'])
            self.config["optimization_functions"].catDomain.ClearField("catValues")
            self.config["optimization_functions"].catDomain.catValues.extend(self.reg_optimization_functions)
        elif configParameter.subSet.element[0] in self.class_optimization_functions:
            self.config["label"].catDomain.ClearField("catValues")
            self.config["label"].catDomain.catValues.extend(self.class_labels)
            self.config["classification_or_regression"].catDomain.ClearField("catValues")
            self.config["classification_or_regression"].catDomain.catValues.extend(['CLASSIFICATION'])
            self.config["optimization_functions"].catDomain.ClearField("catValues")
            self.config["optimization_functions"].catDomain.catValues.extend(self.class_optimization_functions)
        return error, error_msg

    def set_openml_id(self, configParameter):
        self.config['openml_id'].CopyFrom(configParameter)
        return 0, ''

    def set_task_or_dataset(self, configParameter: ConfigurableParameter):
        self.config["task_or_dataset"].CopyFrom(configParameter)
        return 0, ''

    def set_target_column(self, configParameter):
        self.config["target_column"].CopyFrom(configParameter)
        return 0, ''

    def set_classification_or_regression(self, configParameter: ConfigurableParameter):
        self.config["classification_or_regression"].CopyFrom(configParameter)
        if configParameter.WhichOneof('value') == 'nonSetParameter':
            if self.config['label'].WhichOneof('value') == 'nonSetParameter' or (self.config['label'].stringval in self.reg_labels and self.config['label'].stringval in self.class_labels):
                if self.config['optimization_functions'].WhichOneof('value') == 'nonSetParameter':
                    self.config["label"].catDomain.ClearField("catValues")
                    self.config["label"].catDomain.catValues.extend(self.labels)
                    self.config["optimization_functions"].catDomain.ClearField("catValues")
                    self.config["optimization_functions"].catDomain.catValues.extend(self.optimization_functions)
                    self.config["classification_or_regression"].catDomain.ClearField("catValues")
                    self.config["classification_or_regression"].catDomain.catValues.extend(['CLASSIFICATION', 'REGRESSION'])
            elif self.config['optimization_functions'].WhichOneof('value') == 'nonSetParameter':
                self.config["label"].catDomain.ClearField("catValues")
                self.config["label"].catDomain.catValues.extend(self.labels)
        elif configParameter.stringval == 'REGRESSION':
            self.config["label"].catDomain.ClearField("catValues")
            self.config["label"].catDomain.catValues.extend(self.reg_labels)
            self.config["optimization_functions"].catDomain.ClearField("catValues")
            self.config["optimization_functions"].catDomain.catValues.extend(self.reg_optimization_functions)
        elif configParameter.stringval == 'CLASSIFICATION':
            self.config["label"].catDomain.ClearField("catValues")
            self.config["label"].catDomain.catValues.extend(self.class_labels)
            self.config["optimization_functions"].catDomain.ClearField("catValues")
            self.config["optimization_functions"].catDomain.catValues.extend(self.class_optimization_functions)

        return 0, ''

    def set_label(self, configParameter: ConfigurableParameter):
        self.config['label'].CopyFrom(configParameter)
        if configParameter.WhichOneof('value') == 'nonSetParameter' or (configParameter.stringval in self.reg_labels and configParameter.stringval in self.class_labels):
            if self.config['classification_or_regression'].WhichOneof('value') == 'nonSetParameter':
                if self.config['optimization_functions'].WhichOneof('value') == 'nonSetParameter':
                    self.config["optimization_functions"].catDomain.ClearField("catValues")
                    self.config["optimization_functions"].catDomain.catValues.extend(self.optimization_functions)
                    self.config["classification_or_regression"].catDomain.ClearField("catValues")
                    self.config["classification_or_regression"].catDomain.catValues.extend(['CLASSIFICATION', 'REGRESSION'])
            elif self.config['optimization_functions'].WhichOneof('value') == 'nonSetParameter':
                self.config["classification_or_regression"].catDomain.ClearField("catValues")
                self.config["classification_or_regression"].catDomain.catValues.extend(['CLASSIFICATION', 'REGRESSION'])

        else:
            if configParameter.stringval in self.reg_labels:
                self.config["optimization_functions"].catDomain.ClearField("catValues")
                self.config["optimization_functions"].catDomain.catValues.extend(self.reg_optimization_functions)
                self.config["classification_or_regression"].catDomain.ClearField("catValues")
                self.config["classification_or_regression"].catDomain.catValues.extend(['REGRESSION'])
            elif configParameter.stringval in self.class_labels:
                self.config["optimization_functions"].catDomain.ClearField("catValues")
                self.config["optimization_functions"].catDomain.catValues.extend(self.class_optimization_functions)
                self.config["classification_or_regression"].catDomain.ClearField("catValues")
                self.config["classification_or_regression"].catDomain.catValues.extend(['CLASSIFICATION'])
        return 0, ''

    def set_train_size(self, configParameter):
        self.config['train_size'].CopyFrom(configParameter)
        return (0, '')

    def set_k_fold_crossval(self, configParameter):
        self.config["k_fold_crossval"].CopyFrom(configParameter)
        return 0, ''

    def _get_non_set_config(self):
        return {
                "train_size": ConfigurableParameter(name="train_size", paramType=ConfigurableParameter.DOUBLE, nonSetParameter= emptyMessage(),
                                                    min=NumericalValue(doubleValue=0), max=NumericalValue(doubleValue=1)),
                "openml_id": ConfigurableParameter(name="openml_id", paramType=ConfigurableParameter.INTEGER, nonSetParameter=emptyMessage(), min=NumericalValue(intValue=1)),
                "task_or_dataset": ConfigurableParameter(name="task_or_dataset", paramType=ConfigurableParameter.CATEGORICAL, nonSetParameter=emptyMessage(),
                                                         catDomain=CategoricalDomain(catValues=["TASK", "DATASET"])),
                "target_column": ConfigurableParameter(name="target_column ('default' for default)",
                                                       paramType=ConfigurableParameter.STRING,
                                                       nonSetParameter=emptyMessage()),
                "classification_or_regression": ConfigurableParameter(name="classification_or_regression",
                                                                      paramType=ConfigurableParameter.CATEGORICAL,
                                                                      nonSetParameter=emptyMessage(),
                                                                      catDomain=CategoricalDomain(catValues=["CLASSIFICATION", "REGRESSION"])),
                "k_fold_crossval": ConfigurableParameter(name="k_fold_crossval (off if value is 1)",nonSetParameter= emptyMessage(),
                                                         paramType=ConfigurableParameter.INTEGER,
                                                         min=NumericalValue(intValue=1)),
                "optimization_functions": ConfigurableParameter(name="optimization_functions", nonSetParameter=emptyMessage(),
                                                                paramType=ConfigurableParameter.SUBSET,
                                                                catDomain=CategoricalDomain(catValues=self.optimization_functions)),
                "label": ConfigurableParameter(name="label", nonSetParameter=emptyMessage(), paramType=ConfigurableParameter.CATEGORICAL, catDomain=CategoricalDomain(catValues=self.labels))
            }


if __name__ == "__main__":
    evalua = Evaluator()
    #print(evalua.data.get_training_instances(0.5))
    #warnings.filterwarnings('ignore', category=np.VisibleDeprecationWarning)
    #with open("backend/evaluator/test/prototype.json", "r") as file:
    #    componentDesc = file.read()
    #candid = Candidate()
    #candid.componentDescription = componentDesc
    #candid.id = 1
    #candid.shareOfTrainingInstances = 0.7
    #evalua.evaluate(candid)
    for label in evalua.reg_labels:
        for l in evalua.class_labels:
            if l== label:
                print(label)

