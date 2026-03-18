import openml
from sklearn.preprocessing import OneHotEncoder
from sklearn.compose import ColumnTransformer
from sklearn.compose import make_column_selector
import pandas as pd

def loadOpenMLData(datasetID):
    dataset = openml.datasets.get_dataset(datasetID)
    X, y, categorical_indicator, attribute_names= dataset.get_data(dataset_format="dataframe", target=dataset.default_target_attribute)
    return X, y

def loadOpenMLTask(taskID):
    task = openml.tasks.get_task(taskID)
    return task

def getTaskType(task):
    if task.task_type == "Supervised Classification":
        return "CLASSIFICATION"
    elif task.task_type == "Supervised Regression":
        return "REGRESSION"
    else:
        return "UNSPECIFIED"

def getTaskData(taskID):
    task=openml.tasks.get_task(taskID)
    X, y = task.get_X_and_y(dataset_format="dataframe")
    return X, y


def convertCategoricaltoNumeric(X):
    preprocessor = ColumnTransformer(
        transformers=[('cat', OneHotEncoder(drop='first', handle_unknown='ignore', sparse=False), make_column_selector(dtype_include='category'))], remainder='passthrough')
    X = preprocessor.fit_transform(X)
    X_as_dataframe = pd.DataFrame(X)
    return X_as_dataframe

def encodeTargets(y):
    if(y.dtype == 'category'):
        y = pd.factorize(y)
    return y

#  todo unused method
'''
# Task ID to be entered by USER
if __name__ == "__main__":
    taskID = 32
    task = loadOpenMLTask(282)
    print(task.estimation_procedure)
'''

