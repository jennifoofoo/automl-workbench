import logging
import pathlib
import random
import unittest
from pathlib import Path

from ConfigSpace import ConfigurationSpace, Categorical, OrConjunction, EqualsCondition
from backend.optimizer.python.datastructures import Repository
from backend.optimizer.python.smac_optimizer.smac_optimizer import SmacOptimizer
from amltk import Metric
from amltk.optimization.optimizers.smac import SMACOptimizer
from cProfile import Profile
from pstats import SortKey, Stats


from db.interface_pb2 import CandidateRequest, OptimizationFunction, Label, emptyMessage, SetUpRequest
from backend.test.test_optimizer import test_request_candidates


class TestSmacOptimizer(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        search_space, repo = test_request_candidates.get_test_searchspace()
        label= Label(name_of_label="interface_c")
        optimization_functions=OptimizationFunction(optimizationFunctions= ["accuracy"])
        cls.optimizer = SmacOptimizer()
        request = SetUpRequest(searchSpace=search_space, label=label, functions=optimization_functions)
        cls.optimizer.setUp(request)
        cls.delimiter = cls.optimizer.delimiter

    def test_init_config_space(self):
        self.optimizer.init_config_space()
        config_space = self.optimizer.configuration_space
        conditions = config_space.get_conditions()
        hyperparameters = list(config_space.keys())

        msg = "a hyperparameter is missing"

        self.assertIn("root", hyperparameters, msg)
        # parameter of a component
        self.assertIn("base_component_b"+self.delimiter+"strategy", hyperparameters, msg)
        # subcomponent parameter of a component
        self.assertIn("ext_component_c"+self.delimiter+"A", hyperparameters, msg)

        msg = "a hyperparameter does not have the necessary condition"
        self.assertIn(EqualsCondition(config_space["base_component_b"+self.delimiter+"strategy"], config_space["ext_component_a"+self.delimiter+"B"], "base_component_b"),
                      config_space.get_conditions(), msg)
        self.assertIn(OrConjunction(
            EqualsCondition(config_space["base_component_a"+self.delimiter+"criterion"], config_space["ext_component_c"+self.delimiter+"A"], "base_component_a"),
            EqualsCondition(config_space["base_component_a"+self.delimiter+"criterion"], config_space["ext_component_c"+self.delimiter+"A2"], "base_component_a"))
            , config_space.get_conditions(), msg)
        msg = "the domain of the categorical (interface) hyperparameter is not defined right"

        a_interface_parameter = config_space["ext_component_c"+self.delimiter+"A"]
        print(a_interface_parameter)
        # self.assertEqual(set(a_interface_parameter.meta) == set("ext_component_a", "base_component_a"), msg)


    def test_turn_to_config_space_to_candidate(self):
        index_path = Path("/home/louis/IdeaProjects/sep-automlworkbench/db/data/sklearn-regression.json")
        self.repo = Repository.parse_file(index_path)
        self.optimizer.index_path= index_path
        self.optimizer.label="BasicRegressor"
        self.optimizer.init_config_space()
        self.optimizer.create_smac()
        candidate_info = self.optimizer.smac.ask()
        candidate = self.optimizer.smac_info_to_component(candidate_info)
        print(candidate_info)
        print(candidate)
        candidate_info2 = self.optimizer.smac.ask()
        print(candidate_info2)
        assert True

    def test_python_searchspaces(self):
        cs_list = []
        index_path = Path("/home/louis/IdeaProjects/sep-automlworkbench/db/data/sklearn-regression.json")
        self.repo = Repository.parse_file(index_path)
        self.optimizer = SmacOptimizer()
        self.optimizer.index_path= index_path
        self.optimizer.label="BasicRegressor"
        self.optimizer.init_config_space()
        cs_list.append(self.optimizer.configuration_space)
        for label in ["BaseLearner", "sklearn.decomposition.PCA"]: #"AbstractRegressor"
            self.optimizer.label=label
            self.optimizer.init_config_space()
            cs_list.append(self.optimizer.configuration_space)
        print(self.optimizer.configuration_space)
        for cs in cs_list:
            print("number_of_conditions "+str(len(cs.get_conditions()))+
              " nr of hyperparameters "+str(len(cs.get_hyperparameters())))
        return cs_list

    def test_java_searchspace(self):

        index_path = Path("/home/louis/IdeaProjects/sep-automlworkbench/db/data/multi_label_classification/meka/mlplan-meka.json")
        self.repo = Repository.parse_file(index_path)
        self.optimizer = SmacOptimizer()
        self.optimizer.index_path= index_path
        self.optimizer.label= 'meka.classifiers.multilabel.meta.BaggingML' #"MetaMLClassifier"
        self.delimiter = self.optimizer.delimiter
        self.optimizer.optimization_functions=["accuracy"]
        self.optimizer.init_config_space()
        assert True
        print("number_of_conditions "+str(len(self.optimizer.configuration_space.get_conditions()))+
              " nr of hyperparameters "+str(len(self.optimizer.configuration_space.get_hyperparameters())))
        return self.optimizer.configuration_space

    def test_ask_and_create_smac(self):
        self.optimizer.configuration_space = self.test_java_searchspace()
        metrics=[Metric("accuracy")]
        smac = SMACOptimizer.create(space=self.optimizer.configuration_space, metrics=metrics)

    def test(self):
        assert True
        candidate_info = self.optimizer.smac.ask()
        candidate = self.optimizer.smac_info_to_component(candidate_info)
        print(candidate_info)
        print(candidate)
        candidate_info2 = self.optimizer.smac.ask()
        print(candidate_info2)
        assert True

    @unittest.skip # takes too long
    def test_get_candidates_rpc(self):
        root_dir = str(pathlib.Path(__file__).parents[2].resolve())
        optimizer = SmacOptimizer()
        searchspaces = ["/db/data/sklearn-classification.json", "/db/data/sklearn-regression.json"]#, "/db/data/multi_label_classification/meka/mlplan-meka.json"]
        label_searchspace_dict= {
            "/db/data/multi_label_classification/meka/mlplan-meka.json": [
                    "meka.classifiers.multilabel.CDT",
                    "meka.classifiers.multilabel.RAkEL",
                    "meka.classifiers.multilabel.meta.EM",
                    "meka.classifiers.multilabel.meta.CM",
                    "meka.classifiers.multilabel.CCq",
                    "meka.classifiers.multilabel.PSt",
                    "meka.classifiers.multilabel.CDN",
                    "BasicMLClassifier",
                    "meka.classifiers.multilabel.CC",
                    "meka.classifiers.multilabel.meta.RandomSubspaceML",
                    "meka.classifiers.multilabel.PMCC",
                    "meka.classifiers.multilabel.BPNN",
                    "meka.classifiers.multilabel.DBPNN",
                    "meka.classifiers.multilabel.FW",
                    "meka.classifiers.multilabel.MLCBMaD",
                    "meka.classifiers.multilabel.BR",
                    "meka.classifiers.multilabel.RAkELd",
                    "meka.classifiers.multilabel.PS",
                    "ProblemTransformationMethod",
                    "meka.classifiers.multilabel.meta.MBR",
                    "meka.classifiers.multilabel.RT",
                    "meka.classifiers.multilabel.meta.BaggingML",
                    "meka.classifiers.multilabel.PCC",
                    "meka.classifiers.multilabel.MCC",
                    "meka.classifiers.multilabel.HASEL",
                    "meka.classifiers.multilabel.meta.SubsetMapper",
                    "meka.classifiers.multilabel.meta.BaggingMLdup",
                    "MetaMLClassifier",
                    "meka.classifiers.multilabel.CT",
                    "meka.classifiers.multilabel.MajorityLabelset",
                    "meka.classifiers.multilabel.LC",
                    "meka.classifiers.multilabel.BRq",
                    "meka.classifiers.multilabel.BCC",
                    "MLClassifier",
                    "meka.classifiers.multilabel.meta.EnsembleML"
                ],
            "/db/data/sklearn-classification.json": [
                    "sklearn.neural_network.MLPClassifier",
                    "sklearn.feature_selection.VarianceThreshold",
                    "BasicPreprocessor",
                    "tpot.builtins.ZeroCount",
                    "Preprocessing",
                    "sklearn.decomposition.FastICA",
                    "sklearn.feature_selection.SelectFromModel",
                    "sklearn.feature_selection.RFE",
                    "sklearn.preprocessing.MaxAbsScaler",
                    "sklearn.preprocessing.PolynomialFeatures",
                    "sklearn.naive_bayes.MultinomialNB",
                    "BasicClassifier",
                    "sklearn.preprocessing.MinMaxScaler",
                    "sklearn.cluster.FeatureAgglomeration",
                    "sklearn.linear_model.SGDClassifier",
                    "sklearn.neighbors.KNeighborsClassifier",
                    "sklearn.preprocessing.RobustScaler",
                    "sklearn.linear_model.LogisticRegression",
                    "xgboost.XGBRFClassifier",
                    "sklearn.preprocessing.Binarizer",
                    "sklearn.decomposition.PCA",
                    "sklearn.ensemble.GradientBoostingClassifier",
                    "sklearn.feature_selection.f_classif",
                    "sklearn.ensemble.ExtraTreesClassifier",
                    "AgglomerationPreprocessing",
                    "sklearn.pipeline.make_pipeline",
                    "Stacking",
                    "AbstractClassifier",
                    "EnsembleClassifier",
                    "BaseLearner",
                    "FeatureSelection",
                    "DecompositionPreprocessing",
                    "sklearn.kernel_approximation.RBFSampler",
                    "sklearn.feature_selection.SelectFwe",
                    "sklearn.ensemble.RandomForestClassifier",
                    "sklearn.preprocessing.Normalizer",
                    "tpot.builtins.StackingEstimator",
                    "sklearn.dummy.DummyClassifier",
                    "sklearn.preprocessing.StandardScaler",
                    "MLPipeline",
                    "tpot.builtins.OneHotEncoder",
                    "sklearn.svm.LinearSVC",
                    "sklearn.naive_bayes.GaussianNB",
                    "xgboost.XGBClassifier",
                    "AbstractPreprocessor",
                    "sklearn.feature_selection.SelectPercentile",
                    "sklearn.naive_bayes.BernoulliNB",
                    "sklearn.tree.DecisionTreeClassifier",
                    "sklearn.kernel_approximation.Nystroem"
                    ],
            "/db/data/sklearn-regression.json": [
                    "sklearn.feature_selection.VarianceThreshold",
                    "BasicPreprocessor",
                    "tpot.builtins.ZeroCount",
                    "Preprocessing",
                    "sklearn.neighbors.KNeighborsRegressor",
                    "sklearn.feature_selection.RFE",
                    "sklearn.linear_model.OrthogonalMatchingPursuit",
                    "sklearn.preprocessing.MaxAbsScaler",
                    "sklearn.tree.ExtraTreeRegressor",
                    "sklearn.cluster.FeatureAgglomeration",
                    "sklearn.svm.NuSVR",
                    "AbstractRegressor",
                    "sklearn.decomposition.PCA",
                    "sklearn.ensemble.AdaBoostRegressor",
                    "AgglomerationPreprocessing",
                    "sklearn.pipeline.make_pipeline",
                    "sklearn.dummy.DummyRegressor",
                    "BasicRegressor",
                    "sklearn.linear_model.BayesianRidge",
                    "FeatureSelection",
                    "DecompositionPreprocessing",
                    "sklearn.kernel_approximation.RBFSampler",
                    "sklearn.ensemble.RandomForestRegressor",
                    "sklearn.feature_selection.SelectFwe",
                    "sklearn.preprocessing.Normalizer",
                    "sklearn.preprocessing.StandardScaler",
                    "sklearn.svm.LinearSVR",
                    "MLPipeline",
                    "tpot.builtins.OneHotEncoder",
                    "sklearn.linear_model.SGDRegressor",
                    "sklearn.linear_model.Lasso",
                    "sklearn.linear_model.LinearRegression",
                    "sklearn.feature_selection.SelectPercentile",
                    "sklearn.kernel_approximation.Nystroem",
                    "sklearn.ensemble.GradientBoostingRegressor",
                    "sklearn.ensemble.ExtraTreesRegressor",
                    "sklearn.feature_selection.SelectFromModel",
                    "sklearn.decomposition.FastICA",
                    "sklearn.linear_model.ElasticNet",
                    "sklearn.preprocessing.PolynomialFeatures",
                    "sklearn.preprocessing.MinMaxScaler",
                    "sklearn.preprocessing.RobustScaler",
                    "sklearn.preprocessing.Binarizer",
                    "sklearn.linear_model.PassiveAggressiveRegressor",
                    "sklearn.tree.DecisionTreeRegressor",
                    "sklearn.feature_selection.f_classif",
                    "sklearn.linear_model.LassoLars",
                    "sklearn.linear_model.HuberRegressor",
                    "BaseLearner",
                    "sklearn.linear_model.ARDRegression",
                    "FeatureImportanceEstimator",
                    "sklearn.svm.SVR",
                    "sklearn.linear_model.Ridge",
                    "AbstractPreprocessor"
                ]

        }
        for searchspacepath in searchspaces:
            # todo
            searchspace = None
            for _ in range(0, 2): #label in label_searchspace_dict[searchspacepath]:
                label = random.choice(label_searchspace_dict[searchspacepath])
                request_for_candidates = CandidateRequest(numberOfCandidates=3, label=Label(name_of_label=label), functions=OptimizationFunction())
                logging.debug(label)
                answer = optimizer.requestCandidates(request_for_candidates)
                print(answer)
                logging.debug("there is an answer")
                assert len(answer.candidate) == 3

    def test_random_tell_smac(self):
        self.setUp()
        self.optimizer.init_config_space()
        self.optimizer.create_smac()
        _metrics={"accuracy": 0.5}
        candidate_info = self.optimizer.smac.ask()
        report = candidate_info.fail()

        candidate_info = self.optimizer.smac.ask()
        #report = candidate_info.success(accuracy=0.5) #_metrics
        #report = candidate_info.success(**_metrics) #**_metrics necessary the stars

        self.optimizer.smac.tell(report)
        assert True

    def test_performance_test_space(self):
        cs = ConfigurationSpace()
        items=["apple", "pea", "pear"]
        mode = 2
        if(mode==0):
            for number in range(1100):
                cs.add_hyperparameter(Categorical(name=(str(number)), items=items))
        elif(mode==1): # with the init and the rest
            space = {}
            for number in range(1700):
                space[str(number)] = items
            print(space)
            cs2 = ConfigurationSpace(seed=1234, space=space)
        elif mode == 2:
            cs3 = ConfigurationSpace()
            cs4 = ConfigurationSpace()
            for number in range(250):
                cs3.add_hyperparameter(Categorical(name=str(number), items=items))
            parent_parameter=Categorical(name="parent", items=range(100))
            cs4.add_hyperparameter(parent_parameter)
            for number in range(60):
                (cs4.add_configuration_space
                 ("parentspace"+str(number), cs3, ":", {"parent": parent_parameter, "value": number}))
        elif mode == 3:
            cs4 = ConfigurationSpace()
            space2 = {}
            for number in range(60):
                space2[str(number)+'param']=(0, number+1)
            parent_parameter=Categorical(name="parent", items=range(160))
            cs4.add_hyperparameter(parent_parameter)
            cs3 = ConfigurationSpace(seed=1233, space=space2)
            for number in range(50):
                (cs4.add_configuration_space
                ("parentspace"+str(number), cs3, ":", {"parent": parent_parameter, "value": number}))
            print(cs4)
        return cs

    def test_smac_runtime(self):
        cs = self.test_python_searchspaces()[0]
        metrics_list=[Metric("metric1"), Metric("metric2")]
        self.test_smac_creation(metrics_list, cs)

    def test_smac_creation(self, metrics, config_space):
        self.smac = SMACOptimizer.create(space=config_space, metrics=metrics)

    def test_forbidden_clauses(self):
        searchspacepath = "/db/data/sklearn-classification.json"
        root_dir = str(pathlib.Path(__file__).parents[2].resolve())
        optimizer = SmacOptimizer()
        label = "sklearn.neural_network.MLPClassifier"
        optimizer.setUp(SetUpRequest(searchSpace=test_request_candidates.get_test_searchspace()[0], label=Label(name_of_label=label), functions=OptimizationFunction()))
        request_for_candidates = CandidateRequest(numberOfCandidates=3)
        answer = optimizer.requestCandidates(request_for_candidates)
        print(answer)
        print(optimizer.configuration_space)
        label = "sklearn.svm.LinearSVC"
        optimizer.setUp(SetUpRequest(searchSpace=test_request_candidates.get_test_searchspace()[0], label=Label(name_of_label=label), functions=OptimizationFunction()))
        request_for_candidates = CandidateRequest(numberOfCandidates=3)
        answer = optimizer.requestCandidates(request_for_candidates)
        print(answer)
        print(optimizer.configuration_space)


    def test_performance(self):
        with Profile() as profile:
            print(f"{self.test_smac_runtime() = }")
            (
                Stats(profile)
                .strip_dirs()
                .sort_stats(SortKey.CUMULATIVE) #SortKey.TIME
                .print_stats()
            )

    def test_request_candidates(self):
        number_of_samples = 4
        searchspace, repo = test_request_candidates.get_test_searchspace()
        label = Label(name_of_label="base_component_a")
        function_names = ["test_function_one", "test_function_two"]
        functions = OptimizationFunction(optimizationFunctions=function_names)
        first_request = CandidateRequest(numberOfCandidates=number_of_samples)
        smac = SmacOptimizer()
        config = smac.getOptimizerConfig(emptyMessage())
        smac.setUp(request=SetUpRequest(searchSpace=searchspace, label=label, functions=functions))
        candidates = smac.requestCandidates(request=first_request, context=None)

        #candidate_desc =  '{"component": {"name": "base_component_a", "providedInterface": ["interface_a"], "requiredInterface": [], "parameters": [{"name": "criterion", "default": "gini", "type": "cat", "values": ["gini", "entropy"]}, {"name": "max_depth", "default": 6, "type": "int", "min": 1, "max": 11}, {"name": "double_parameter", "default": 1.35, "type": "double", "min": 1, "max": 1}, {"name": "boolean", "default": "True", "type": "cat", "values": ["True", "False"]}]}, "parameterValues": {"criterion": "entropy", "max_depth": 6, "boolean": "True"}, "satisfactionOfRequiredInterfaces": {}}'
        #values = 'parameterValues": {"criterion": "entropy", "max_depth": 6, "boolean": "True"}'
        #candidate = Candidate(componentDescription=candidate_desc, shareOfTrainingInstances=0.5, id=3)
        #dummy_evaluation = test_request_candidates.get_dummy_evaluation([candidate], functions)
        dummy_evaluation = test_request_candidates.get_dummy_evaluation(candidates.candidate, functions)
        request_without_setup = CandidateRequest(numberOfCandidates=3, evaluationReport=dummy_evaluation)
        candidates = smac.requestCandidates(request_without_setup)
        second_eval = test_request_candidates.get_dummy_evaluation(candidates.candidate, functions)
        smac.requestCandidates(request=CandidateRequest(numberOfCandidates=3, evaluationReport=second_eval))



    def test_default_setting_linearsvc(self):
        candidate_desc = {
            "component":
                {"name":"sklearn.svm.LinearSVC",
                        "providedInterface" : [ "AbstractClassifier", "BasicClassifier", "BaseLearner" ] ,
                 "parameters" : [ {
                     "name" : "penalty",
                     "default" : "l1",
                     "type" : "cat",
                     "values" : [ "l1", "l2" ]
                 }, {
                     "name" : "loss",
                     "default" : "squared_hinge",
                     "type" : "cat",
                     "values" : [ "squared_hinge" ]
                 }, {
                     "name" : "tol",
                     "default" : 1.0E-5,
                     "type" : "cat",
                     "values" : [ 1.0E-5, 1.0E-4, 0.001, 0.01, 0.1 ]
                 }, {
                     "name" : "C",
                     "default" : 1.0E-4,
                     "type" : "cat",
                     "values" : [ 1.0E-4, 0.001, 0.01, 0.1, 0.5, 1.0, 5.0, 10.0, 15.0, 20.0, 25.0 ]
                 }, {
                     "name" : "dual",
                     "default" : "True",
                     "type" : "cat",
                     "values" : [ "True", "False" ]
                 } ],
                 "requiredInterface" : [ ],
                 "parameterValues": {"penalty":"l1", "tol":1.0E-5, "C":1.0E-4, "dual":"True"}, "satisfactionOfRequiredInterfaces": {}
                 }
        }


