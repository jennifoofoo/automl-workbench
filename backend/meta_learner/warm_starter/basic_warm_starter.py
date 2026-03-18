import argparse
import logging

import openml

from backend.meta_learner.helper.MetaLearnerHelper import MetaLearnerHelper
from backend.meta_learner.warm_starter.warm_starter_service import WarmStartingService
from db.interface_pb2 import CandidateRequest, EvaluationReport

logger = logging.getLogger(__name__)


class BasicWarmStarter(WarmStartingService, MetaLearnerHelper):
    """
    Generates warm-starting candidates by finding similar datasets via meta-features
    and transferring their best-performing hyperparameter configurations.
    """

    def getWarmstartingCandidates(self, request: CandidateRequest, context=None) -> EvaluationReport:
        similar_datasets, components_with_label = self._get_similar_datasets_and_components()
        hyperparameter_set = self._distribute_candidates_across_datasets(
            similar_datasets, components_with_label, request.numberOfCandidates
        )

        if not hyperparameter_set:
            return EvaluationReport(report=[])

        hyperparameter_set = self.clean_hyperparameters(hyperparameter_set)
        candidates = self.generate_candidates(hyperparameter_set, components_with_label)
        return self.evaluate_candidates(candidates)

    def _get_similar_datasets_and_components(self) -> tuple[list, list]:
        similar_datasets = self.get_similar_datasets(self.open_ml_id, k=3)
        components_with_label = self.resolve_label_to_components(self.search_space, self.label)
        return similar_datasets, components_with_label

    def _distribute_candidates_across_datasets(self, similar_datasets: list,
                                                components_with_label: list,
                                                num_candidates_needed: int) -> list:
        """Distributes candidate retrieval across similar datasets proportionally."""
        if num_candidates_needed is None:
            num_candidates_needed = 10

        tasks = openml.tasks.list_tasks(tag="OpenML100", output_format="dataframe")
        tasks_list = tasks['tid'].tolist()
        num_datasets = len(similar_datasets)
        candidates_per_dataset = num_candidates_needed // num_datasets
        remainder = num_candidates_needed % num_datasets

        hyperparameter_set = []
        for i, similar_dataset_id in enumerate(similar_datasets):
            num_candidates = candidates_per_dataset + (1 if i < remainder else 0)
            matching_tasks = [
                tid for tid in tasks_list
                if openml.tasks.get_task(tid).dataset_id == similar_dataset_id
            ]
            if not matching_tasks:
                logger.info("No task found for dataset %s", similar_dataset_id)
                continue

            runs = self.get_runs_for_task_with_components(components_with_label, matching_tasks[0])
            if runs is not None:
                best_settings = self.get_best_parameter_settings_from_runs(
                    runs, num_candidates=num_candidates
                )
                hyperparameter_set.extend(best_settings)

        return hyperparameter_set


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Start the warm starter service')
    parser.add_argument('--flask_server_port', '--fsp', default=50050, type=str)
    parser.add_argument('--start_with_standard_port', '--sp', action='store_true')
    args = parser.parse_args()

    starter = BasicWarmStarter()
    if args.start_with_standard_port:
        starter.serve(port=50057, flask_server_port=args.flask_server_port)
    else:
        starter.start_metalearner_servicer(args.flask_server_port)
