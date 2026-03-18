import os
import unittest
import backend.evaluator.python.sklearn_evaluator.dataencapsulation as dataencaps

class TestDataencapsulation(unittest.TestCase):

    def test_constructor(self):
        ds = dataencaps.DataStore(target_feature="REGRESSION", target_column="V2", openML_ID=1464, dataInput="DATASET",
                                  train_size=0.8)

        path_file = os.path.dirname(os.path.realpath(__file__))
        root_path = path_file+"/../../"
        with open(root_path+"backend/test/OpenML_1464_column_V2.txt", "r") as file:
            target_column = list(map(float, file.read().splitlines()))
        self.assertEqual(len(ds.targets), 748)
        self.assertEqual(ds.targets.tolist(), target_column)


if __name__ == "__main__":
    unittest.main()