from db.interface_pb2 import ConfigurableParameter, Minimum, Maximum, CategoricalValue, CategoricalDomain, Candidate, Candidates, EvaluationData, EvaluationReport, Function, OptimizationFunction, ConfigOptions

_standard_config = {
    # train size in train-test split
    "train_size": ConfigurableParameter(name="train_size",
                                        doubleVal=0.8, min=Minimum(doubleMin=0.1), max=Maximum(doubleMax=0.9)),
    "openml_id": ConfigurableParameter(name="openml_id",
                                       intValue=31, min=Minimum(intMin=1),
                                       catDomain=CategoricalDomain(catValues=[
                                           CategoricalValue(name="data_input: \'TASK\' or \'DATASET\'", stringValue="TASK"),
                                           # per default target_column from open_ML is used if string_val == "default-target"
                                           # you can find the target_columns in on openML in the "Analysis" tab of a dataset
                                           # value of "target_column" is ignored if openML Task is used
                                           CategoricalValue(name="Target Column as you can find the target_columns on openML in the \'Analysis\' tab of a dataset", stringValue="default-target"),
                                           # REGRESSION or CLASSIFICATION, use this for custom datasets and custom prediction
                                           # BE AWARE: Value might not be changed when an OpenML task is given
                                           CategoricalValue(name="target_feature: \'REGRESSION\' OR \'CLASSIFICATION\'", stringValue="CLASSIFICATION"),
                                           # if k < 2, it is off
                                           CategoricalValue(name="k_fold_crossval", stringValue="1")
                                       ])),
    "optimization_functions": ConfigurableParameter(name="optimization_functions", optFun=OptimizationFunction(optimizationFunctions=["sklearn.metrics.accuracy_score"]))
}

dataset_crossval_config = {
    # train size in train-test split
    "train_size": ConfigurableParameter(name="train_size",
                                        doubleVal=0.8, min=Minimum(doubleMin=0.1), max=Maximum(doubleMax=0.9)),
    "openml_id": ConfigurableParameter(name="openml_id",
                                       intValue=31, min=Minimum(intMin=1),
                                       catDomain=CategoricalDomain(catValues=[
                                           CategoricalValue(name="data_input", stringValue="DATASET"),
                                           # per default target_column from open_ML is used if string_val == "default-target"
                                           # you can find the target_columns in on openML in the "Analysis" tab of a dataset
                                           # value of "target_column" is ignored if openML Task is used
                                           CategoricalValue(name="target_column", stringValue="default-target"),
                                           # REGRESSION or CLASSIFICATION, use this for custom datasets and custom prediction
                                           # BE AWARE: Value might not be changed when an OpenML task is given
                                           CategoricalValue(name="target_feature", stringValue="CLASSIFICATION"),
                                           CategoricalValue(name="k_fold_crossval", stringValue="10")
                                       ])),
    "optimization_functions": ConfigurableParameter(name="optimization_functions", optFun=OptimizationFunction(optimizationFunctions=["sklearn.metrics.accuracy_score"]))
}

dataset_train_size_config = {
    # train size in train-test split
    "train_size": ConfigurableParameter(name="train_size",
                                        doubleVal=0.8, min=Minimum(doubleMin=0.1), max=Maximum(doubleMax=0.9)),
    "openml_id": ConfigurableParameter(name="openml_id",
                                       intValue=31, min=Minimum(intMin=1),
                                       catDomain=CategoricalDomain(catValues=[
                                           CategoricalValue(name="data_input", stringValue="DATASET"),
                                           # per default target_column from open_ML is used if string_val == "default-target"
                                           # you can find the target_columns in on openML in the "Analysis" tab of a dataset
                                           # value of "target_column" is ignored if openML Task is used
                                           CategoricalValue(name="target_column", stringValue="default-target"),
                                           # REGRESSION or CLASSIFICATION, use this for custom datasets and custom prediction
                                           # BE AWARE: Value might not be changed when an OpenML task is given
                                           CategoricalValue(name="target_feature", stringValue="CLASSIFICATION"),
                                           CategoricalValue(name="k_fold_crossval", stringValue="1")
                                       ])),
    "optimization_functions": ConfigurableParameter(name="optimization_functions", optFun=OptimizationFunction(optimizationFunctions=["sklearn.metrics.accuracy_score"]))
}

task_train_size_config = {
    # train size in train-test split
    "train_size": ConfigurableParameter(name="train_size",
                                        doubleVal=0.8, min=Minimum(doubleMin=0.1), max=Maximum(doubleMax=0.9)),
    "openml_id": ConfigurableParameter(name="openml_id",
                                       intValue=282, min=Minimum(intMin=1),
                                       catDomain=CategoricalDomain(catValues=[
                                           CategoricalValue(name="data_input", stringValue="TASK"),
                                           # per default target_column from open_ML is used if string_val == "default-target"
                                           # you can find the target_columns in on openML in the "Analysis" tab of a dataset
                                           # value of "target_column" is ignored if openML Task is used
                                           CategoricalValue(name="target_column", stringValue="default-target"),
                                           # REGRESSION or CLASSIFICATION, use this for custom datasets and custom prediction
                                           # BE AWARE: Value might not be changed when an OpenML task is given
                                           CategoricalValue(name="target_feature", stringValue="CLASSIFICATION"),
                                           CategoricalValue(name="k_fold_crossval", stringValue="1")
                                       ])),
    "optimization_functions": ConfigurableParameter(name="optimization_functions", optFun=OptimizationFunction(optimizationFunctions=["sklearn.metrics.accuracy_score"]))
}


_regression_config = {
    # train size in train-test split
    "train_size": ConfigurableParameter(name="train_size",
                                        doubleVal=0.8, min=Minimum(doubleMin=0.1), max=Maximum(doubleMax=0.9)),
    "openml_id": ConfigurableParameter(name="openml_id",
                                       intValue=2295, min=Minimum(intMin=1),
                                       catDomain=CategoricalDomain(catValues=[
                                           CategoricalValue(name="data_input", stringValue="TASK"),
                                           # per default target_column from open_ML is used if string_val == "default-target"
                                           # you can find the target_columns in on openML in the "Analysis" tab of a dataset
                                           # value of "target_column" is ignored if openML Task is used
                                           CategoricalValue(name="target_column", stringValue="default-target"),
                                           # REGRESSION or CLASSIFICATION, use this for custom datasets and custom prediction
                                           # BE AWARE: Value might not be changed when an OpenML task is given
                                           CategoricalValue(name="target_feature", stringValue="REGRESSION"),
                                           CategoricalValue(name="k_fold_crossval", stringValue="1")
                                       ])),
    "optimization_functions": ConfigurableParameter(name="optimization_functions", optFun=OptimizationFunction(optimizationFunctions=["sklearn.metrics.r2_score"]))
}
