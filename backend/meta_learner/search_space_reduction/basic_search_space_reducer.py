import argparse
import json
import logging
import heapq

import openml

from backend.meta_learner.helper.MetaLearnerHelper import MetaLearnerHelper
from backend.meta_learner.search_space_reduction.search_space_reduction_service import SearchSpaceReductionService
from db.interface_pb2 import SearchSpaceRequest, SearchSpace

logger = logging.getLogger(__name__)


class BasicSearchSpaceReducer(SearchSpaceReductionService, MetaLearnerHelper):
    """
    Reduces the search space by evaluating component performance on similar datasets
    and keeping only the top-k performers per dataset.
    """

    def getReducedSearchSpace(self, request: SearchSpaceRequest, context=None) -> SearchSpace:
        search_space = request.searchSpace.components
        mode = (request.mode or "include").lower()
        keep_unknown = (mode == "include")

        similar_datasets = self.get_similar_datasets(self.open_ml_id, k=7)
        reduced = self._reduce_search_space(search_space, similar_datasets, keep_unknown=keep_unknown)
        return SearchSpace(components=reduced)

    def _reduce_search_space(self, search_space, similar_datasets, k=5,
                              keep_unknown=True) -> list[str]:
        """Selects the top-k components from each similar dataset."""
        all_top_components = set()
        all_evaluated_components = set()

        for dataset_id in similar_datasets:
            performances = self._evaluate_components_for_dataset(search_space, dataset_id)
            all_evaluated_components.update(comp for comp, _ in performances)
            top_k = heapq.nlargest(k, performances, key=lambda x: x[1])
            all_top_components.update(comp for comp, _ in top_k)

        if keep_unknown:
            unknown = [c for c in search_space if c not in all_evaluated_components]
            all_top_components.update(unknown)

        return list(all_top_components)

    def _evaluate_components_for_dataset(self, search_space, dataset_id) -> list[tuple[str, float]]:
        """Evaluates each component's historical performance on a dataset."""
        performances = []
        for component_json in search_space:
            try:
                component = json.loads(component_json)
                for comp in component["components"]:
                    perf = self._get_component_performance(comp, dataset_id)
                    performances.append((component_json, perf))
            except json.JSONDecodeError as e:
                logger.error("Invalid component JSON: %s", e)
        return performances

    def _get_component_performance(self, component: dict, dataset_id) -> float:
        """Retrieves average performance for a component on a given dataset from OpenML."""
        model_name = component['name'].split('.')[-1]
        performances = []

        try:
            runs = openml.runs.list_runs(offset=500, task=[dataset_id], size=2000)
            for run_id in runs:
                run = openml.runs.get_run(run_id)
                flow = openml.flows.get_flow(run.flow_id)
                if model_name in flow.name:
                    score = run.evaluations.get('predictive_accuracy', 0.0)
                    performances.append(score)
        except Exception as e:
            logger.warning("Skipping dataset %s: %s", dataset_id, e)

        return sum(performances) / len(performances) if performances else 0.0


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Start the search space reducer service')
    parser.add_argument('--flask_server_port', '--fsp', default=50050, type=str)
    parser.add_argument('--start_with_standard_port', '--sp', action='store_true')
    args = parser.parse_args()

    reducer = BasicSearchSpaceReducer()
    if args.start_with_standard_port:
        reducer.serve(port=50058, flask_server_port=args.flask_server_port)
    else:
        reducer.start_metalearner_servicer(args.flask_server_port)
