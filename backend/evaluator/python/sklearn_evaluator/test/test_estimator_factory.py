import os
import unittest
import json
from sklearn.datasets import load_iris
from sklearn.pipeline import Pipeline
from sklearn.kernel_approximation import RBFSampler # needed for isInstance() check
from sklearn.ensemble import ExtraTreesClassifier # needed for isInstance() check

import backend.evaluator.python.sklearn_evaluator.estimator_factory as pipeline


class TestPipeline(unittest.TestCase):
    def setUp(self):
        path_file = os.path.dirname(os.path.realpath(__file__))
        root_path = path_file+"/../../../../../"
        """
        Setup which takes the JSON Specification for the pipeline (so far, the prototype.json is hardcoded)
        and actually initiates the iris dataset for testing purposes
        """
        with open(root_path+'backend/evaluator/python/sklearn_evaluator/test/prototype.json', 'r') as file:
            _componentDescription = json.load(file)
        self.componentDescription = _componentDescription
        with open(root_path+'backend/evaluator/python/sklearn_evaluator/test/PrototypeRegression.json') as file:
            _componentDescriptionRegression = json.load(file)
        self.componentDescriptionRegression = _componentDescriptionRegression
        self.X, self.y = load_iris(return_X_y=True)

    def test_createComponentsWithPrototype(self):
        components = pipeline.create_estimator_from_top_component(self.componentDescription)
        self.assertEqual(len(components), 2,
                         'Creating the components (learner and preprocessor from prototype.json) did not create '
                         'exactly two components')
        self.assertIsInstance(components, Pipeline)
        self.assertIsInstance(components[0], RBFSampler)
        self.assertIsInstance(components[1], ExtraTreesClassifier)


if __name__ == "__main__":
    unittest.main()
