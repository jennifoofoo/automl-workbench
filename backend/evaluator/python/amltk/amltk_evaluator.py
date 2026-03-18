
from amltk.scheduling import Scheduler

from rich import print
from db.interface_pb2 import ConfigurableParameter, NumericalValue, CategoricalDomain, EvaluationReport, emptyMessage
import time
import json
import backend.evaluator.python.searchspace as sp


class AmltkEvaluator:
    def __init__(self):
        with open("db/data/scores/class_score_func.json", "r") as class_fun_file:
            class_funs = json.load(class_fun_file)
            self.class_optimization_functions = [*class_funs]
        with open("db/data/scores/regression_score_func.json", "r") as reg_fun_file:
            reg_funs = json.load(reg_fun_file)
            self.reg_optimization_functions = [*reg_funs]
        self.optimization_functions = self.class_optimization_functions + self.reg_optimization_functions

        self.class_labels = sp.getLabels(sp.getSearchSpace("CLASSIFICATION")[0])
        self.reg_labels = sp.getLabels(sp.getSearchSpace("REGRESSION")[0])
        self.labels = self.class_labels+self.reg_labels

        self.config = {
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
        self.run_id = 0
        self.run_start_time = 0

    def evaluateCandidates(self, candidates):
        evaluateCandidates_startTime = time.time()
        evaluation_report = EvaluationReport()
        if candidates.runId != self.run_id:
            self.run_start_time = time.time()
            self.run_id = candidates.runId
        for candidate in candidates.candidate:
            evaluation_report.report.append(self.evaluate(candidate))
        evaluateCandidates_endTime = time.time()
        evaluateCandidates_timeSpan = evaluateCandidates_endTime - evaluateCandidates_startTime
        return evaluation_report


scheduler = Scheduler.with_processes(2)
scheduler.run()
print(scheduler)
