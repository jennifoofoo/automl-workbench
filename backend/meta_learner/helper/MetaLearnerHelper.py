import logging

import numpy as np
import openml
from sklearn.impute import SimpleImputer
from sklearn.neighbors import NearestNeighbors

logger = logging.getLogger(__name__)


class MetaLearnerHelper:
    """
    Utility mixin for retrieving OpenML meta-features and finding similar datasets
    via k-Nearest Neighbors. Used by WarmStarter and SearchSpaceReducer.
    """

    def get_meta_features(self, dataset_id) -> dict:
        dataset = openml.datasets.get_dataset(dataset_id)
        return dataset.qualities

    def get_task_datasets_meta_features(self, task_ids: list) -> tuple[list, list]:
        """Retrieves meta-features for datasets associated with the given task IDs."""
        dataset_ids = []
        meta_features = []
        for task_id in task_ids:
            try:
                task = openml.tasks.get_task(task_id)
                features = self.get_meta_features(task.dataset_id)
                if features:
                    meta_features.append(features)
                    dataset_ids.append(task.dataset_id)
            except Exception as e:
                logger.debug("Skipping task %s: %s", task_id, e)
                continue
        return dataset_ids, meta_features

    def standardize_meta_features(self, meta_features: list) -> tuple[np.ndarray, list, list, list]:
        """Standardizes meta-features by imputing missing values and aligning keys."""
        all_keys = list(set().union(*[f.keys() for f in meta_features]))
        filled = [[f.get(key, np.nan) for key in all_keys] for f in meta_features]

        X = np.array(filled)
        num_indices, cat_indices = self._detect_feature_types(filled)

        if num_indices:
            X[:, num_indices] = SimpleImputer(strategy='median').fit_transform(X[:, num_indices])
        if cat_indices:
            X[:, cat_indices] = SimpleImputer(strategy='most_frequent').fit_transform(X[:, cat_indices])

        return X, all_keys, num_indices, cat_indices

    def find_similar_datasets(self, target_meta_features, feature_matrix, dataset_ids,
                              all_keys, num_indices, cat_indices, k=5) -> list:
        """Finds the k most similar datasets to the target using k-NN on meta-features."""
        target = np.array([target_meta_features.get(key, np.nan) for key in all_keys]).reshape(1, -1)

        if num_indices:
            target[:, num_indices] = SimpleImputer(strategy='median').fit_transform(
                target[:, num_indices].reshape(-1, 1)
            ).reshape(1, -1)
        if cat_indices:
            target[:, cat_indices] = SimpleImputer(strategy='most_frequent').fit_transform(
                target[:, cat_indices].reshape(-1, 1)
            ).reshape(1, -1)

        nbrs = NearestNeighbors(n_neighbors=k, algorithm='auto').fit(feature_matrix)
        _, indices = nbrs.kneighbors(target)
        return [dataset_ids[i] for i in indices[0]]

    def get_similar_datasets(self, dataset_id, k=5) -> list:
        """High-level method: finds k similar datasets from OpenML100 via meta-feature similarity."""
        try:
            target_meta_features = self.get_meta_features(dataset_id)
            tasks = openml.tasks.list_tasks(tag="OpenML100", output_format="dataframe")
            task_ids = tasks['tid'].tolist()
            dataset_ids, meta_features = self.get_task_datasets_meta_features(task_ids)
            X, all_keys, num_indices, cat_indices = self.standardize_meta_features(meta_features)
            return self.find_similar_datasets(
                target_meta_features, X, dataset_ids, all_keys, num_indices, cat_indices, k
            )
        except Exception as e:
            logger.warning("Failed to find similar datasets for %s: %s", dataset_id, e)
            return []

    @staticmethod
    def _detect_feature_types(meta_features: list) -> tuple[list, list]:
        num_indices, cat_indices = [], []
        for i in range(len(meta_features[0])):
            values = [f[i] for f in meta_features if f[i] is not None]
            if all(isinstance(v, (int, float, np.number)) for v in values):
                num_indices.append(i)
            else:
                cat_indices.append(i)
        return num_indices, cat_indices
