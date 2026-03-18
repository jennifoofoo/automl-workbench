import unittest
from backend.evaluator.python.sklearn_evaluator import openML_connector as openML
import pandas as pd
import numpy as np

class TestOpenML(unittest.TestCase):


    def test_loadOpenMLData(self):

        # Analyzing X, Y attributes of dataset credit-g

        X, y =  openML.loadOpenMLData(31)

        self.assertEqual(X.shape,(1000, 20))
        self.assertEqual(y.shape,(1000,))
        # Analyzing X, Y attributes of dataset blood-transfusion-service-center
        X, y =  openML.loadOpenMLData(1464)

        self.assertEqual(X.shape,(748, 4))
        self.assertEqual(y.shape,(748,))


    def test_loadOpenMLTask(self):

        task = openML.loadOpenMLTask(31)
        self.assertEqual(task.task_id,31)
        self.assertEqual(openML.getTaskType(task),"CLASSIFICATION")


        task = openML.loadOpenMLTask(2295)
        self.assertEqual(task.task_id,2295)
        self.assertEqual(openML.getTaskType(task),"REGRESSION")


        task = openML.loadOpenMLTask(146714)
        self.assertEqual(task.task_id,146714)
        self.assertEqual(openML.getTaskType(task),"UNSPECIFIED")

    def test_getTaskData(self):


        X, y =  openML.getTaskData(91)

        self.assertEqual(X.shape,(10992, 16))
        self.assertEqual(y.shape,(10992,))

        X, y =  openML.getTaskData(146065)

        self.assertEqual(X.shape,(601, 6))
        self.assertEqual(y.shape,(601,))

    def test_convertCategoricaltoNumeric(self):
        # test input data
        X = pd.DataFrame({'col1': ['A', 'B', 'C', 'D'],
                          'col2': [1, 2, 3, 4]})
        X['col1'] = X['col1'].astype('category')

        # expected output
        expected_output = np.array([[0, 0, 0, 1.],
                                    [1, 0, 0, 2.],
                                    [0, 1, 0, 3.],
                                    [0, 0, 1, 4.]])

        # call the function and compare the result with the expected output
        result = openML.convertCategoricaltoNumeric(X)
        np.testing.assert_array_equal(result, expected_output)


        X = pd.DataFrame({'col1': ['Ali', 'Ahmed', 'Usama'],
                          'col2': [5, 6, 8]})
        X['col1'] = X['col1'].astype('category')

        expected_output = np.array([[1, 0, 5],
                                    [0, 0, 6],
                                    [0, 1, 8]])
        result = openML.convertCategoricaltoNumeric(X)
        np.testing.assert_array_equal(result, expected_output)

    def test_encodeTargets(self):
        # test data
        y = pd.Series(['A', 'B', 'A', 'C'], dtype='category')

        # expected output
        expected_output = np.array([0, 1, 0, 2])

        # call the function and compare the result with the expected output
        result = openML.encodeTargets(y)
        np.testing.assert_array_equal(np.array(result[0]), expected_output)


if __name__ == '__main__':
    unittest.main()

