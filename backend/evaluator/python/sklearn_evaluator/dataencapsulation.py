import pandas as pd
from enum import Enum
from sklearn.model_selection import train_test_split, KFold
from sklearn.impute import SimpleImputer
import backend.evaluator.python.sklearn_evaluator.openML_connector as oML
from sklearn.datasets import fetch_openml
import json
import os

path_to_this_file = os.path.dirname(os.path.realpath(__file__))
root_path = path_to_this_file+"/../../../../"

class DataInput(Enum):
    TASK = 1
    DATASET = 2
    CUSTOM = 3
    MOCK = 4

class TargetFeature(Enum):
    CLASSIFICATION = 1
    REGRESSION = 2
    UNSPECIFIED = 3


class DataStore:
    '''
    Objects of this class are intended to be used only with initial dataset, because changing the dataset is not more
    performant than creating a completely new datastore with new data
    '''
    def __init__(self, target_feature, target_column="default-target", openML_ID=61, dataInput="DATASET",
                 train_size=0.8, cross_val=1, scores=None):
        self.id = openML_ID
        self.TaskOrDataset = getattr(DataInput, dataInput)
        self.train_size = train_size
        if self.TaskOrDataset == DataInput.DATASET:
            target_column = str(target_column)
            X, y = fetch_openml(target_column=target_column, data_id=openML_ID, as_frame='true', return_X_y=True)
            self.samples = oML.convertCategoricaltoNumeric(X)
            self.target_feature = getattr(TargetFeature, target_feature)
            self.targets = y
            if self.target_feature == TargetFeature.CLASSIFICATION:
                self.targets = oML.encodeTargets(self.targets)
                self.num_classes = len(self.targets[1])
                self.targets = self.targets[0]
            if cross_val < 2:
                self.cross_val = 1
            else:
                self.cross_val = cross_val
        elif self.TaskOrDataset == DataInput.TASK:
            self.task = oML.loadOpenMLTask(self.id)
            data_to_transform = oML.getTaskData(self.id)
            self.samples = oML.convertCategoricaltoNumeric(data_to_transform[0])
            self.target_feature = getattr(TargetFeature, oML.getTaskType(self.task))
            self.targets = data_to_transform[1]
            if self.target_feature == TargetFeature.CLASSIFICATION:
                self.targets = oML.encodeTargets(self.targets)
                self.num_classes = len(self.targets[1])
                self.targets = self.targets[0]
            estimation_procedure = self.task.estimation_procedure['type']
            if estimation_procedure == 'crossvalidation':
                self.cross_val = int(self.task.estimation_procedure['parameters']['number_folds'])
            else:
                self.cross_val = 1
                self.train_size = (100 - float(self.task.estimation_procedure['parameters']['percentage'])) / 100
        if self.target_feature == TargetFeature.CLASSIFICATION:
            if self.num_classes == 2:
                self.is_binary_class_problem = True
        else:
            self.is_binary_class_problem = False
        match self.target_feature:
            case TargetFeature.CLASSIFICATION:
                with open(os.path.join(root_path, 'db', 'data', 'scores', 'class_score_func.json'), 'r') as score_dict:
                    self.scores = json.load(score_dict)
            case TargetFeature.REGRESSION:
                with open(os.path.join(root_path, 'db', 'data', 'scores', 'regression_score_func.json'), 'r') as score_dict:
                    self.scores = json.load(score_dict)
        self.splits_memo = {}
        if self.cross_val == 1:
            self.samples_train, self.samples_test, self.targets_train, self.targets_test = train_test_split(self.samples, self.targets, train_size=self.train_size)
            imputer = SimpleImputer()
            imputer.fit(self.samples_train)
            self.samples_train = imputer.transform(self.samples_train)
            self.samples_test = imputer.transform(self.samples_test)
            self.splits_memo[1] = ((self.samples_train, self.targets_train), (self.samples_test, self.targets_test))
        else:
            pass

    def get_training_instances(self, shareOfInstances):
        if self.splits_memo.get(round(shareOfInstances, 2)) is not None:
            return self.splits_memo[shareOfInstances][0]
        else:
            samples, test_samples, targets, test_targets = train_test_split(self.samples_train, self.targets_train,
                                                                                  train_size=shareOfInstances)
            self.splits_memo[shareOfInstances] = ((samples, targets), (self.samples_test, self.targets_test))
            return (samples, targets)

    def get_cross_val_instances(self, train_index, test_index, shareOfInstances):
        self.samples = pd.DataFrame(self.samples)
        samples_train, samples_test = self.samples.iloc[train_index, :], self.samples.iloc[test_index, :]
        self.targets = pd.Series(self.targets)
        targets_train, targets_test = self.targets.iloc[train_index], self.targets.iloc[test_index]
        imputer = SimpleImputer()
        imputer.fit(samples_train)
        samples_train = imputer.transform(samples_train)
        samples_test = imputer.transform(samples_test)
        if shareOfInstances < 1:
            samples_train, _, targets_train, _ = train_test_split(samples_train, targets_train, train_size=shareOfInstances)
        return samples_train, samples_test, targets_train, targets_test

    def get_test_samples(self, shareOfInstances):
        return self.samples_test

    def get_test_targets(self, shareOfInstances):
        return self.targets_test

    def set_train_size(self, train_size):
        if(train_size != self.train_size):
            self.train_size = train_size
            self.splits_memo = {}
            self.samples_train, self.samples_test, targets_train, self.targets_test = train_test_split(self.samples, self.targets,
                                                                                        train_size=self.train_size)
            imputer = SimpleImputer()
            imputer.fit(self.samples_train)
            samples_train = imputer.transform(self.samples_train)
            self.samples_test = imputer.transform(self.samples_test)
            self.splits_memo[1] = ((samples_train, targets_train), (self.samples_test, self.targets_test))
        return True

    def get_k_Fold_generator(self):
        k_fold = KFold(n_splits=self.cross_val, random_state=None)
        k_fold = k_fold.split(self.samples)
        return k_fold


if __name__ == "__main__":
    ds = DataStore(target_feature="CLASSIFICATION", openML_ID=52, dataInput="DATASET",
                   train_size=0.8)
    print(ds.samples)
    X, y = fetch_openml(target_column="default-target", data_id=52, as_frame='auto', return_X_y=True)
    print(X)
    print(y.dtype)
    print(ds.targets)
    print(y)
    #X = fetch_openml(data_id=207, as_fra
    # me=True, target_column="length")
    #print(X.details)
    #print(X.feature_names)
    # samples_train, samples_test, targets_train, targets_test = train_test_split(X, y, train_size=0.8)
    # share = ds.get_training_instances(0.5)
    # etc = sklearn.ensemble.ExtraTreesClassifier()
    # etc.fit(samples_train, targets_train)
    # score = sklearn.metrics.accuracy_score(etc.predict(samples_test), targets_test)
    # print(score)
    # print(share)
