import json
import logging

import openml
from abc import abstractmethod

from backend.meta_learner.meta_learner_service import MetaLearnerService
from backend.optimizer.python.datastructures import Component
from db.interface_pb2 import Candidate, CandidateRequest, Candidates, EvaluationReport

logger = logging.getLogger(__name__)


class WarmStartingService(MetaLearnerService):
    """
    Base service for warm starting. Provides shared methods for retrieving
    historical runs from OpenML, parsing hyperparameters, and generating
    candidate configurations from past top-performing settings.
    """

    @abstractmethod
    def getWarmstartingCandidates(self, request: CandidateRequest, context=None) -> EvaluationReport:
        """Returns warm-starting candidates based on similar tasks."""

    def resolve_label_to_components(self, searchspace, label: str) -> list[dict]:
        """Maps a label to matching components in the search space."""
        components = []
        for component_json in searchspace:
            component = json.loads(component_json)
            for comp in component["components"]:
                if label in comp["providedInterface"] or label == comp["name"]:
                    components.append(comp)
        return components

    def contains_component(self, flow, components: list[dict]) -> bool:
        """Checks if an OpenML flow contains any of the specified components."""
        def normalize(name):
            return name.split('.')[-1]

        component_names = [normalize(c['name']) for c in components]

        if any(name in flow.name for name in component_names):
            return True

        for value in flow.__dict__.values():
            if isinstance(value, str) and any(name in value for name in component_names):
                return True
        return False

    def clean_hyperparameters(self, hyperparameter_sets: list) -> list:
        """Deduplicates hyperparameter sets."""
        unique = []
        seen = set()
        for hp_set in hyperparameter_sets:
            try:
                key = tuple(sorted(
                    (p['oml:component'], p['oml:name'], p['oml:value']) for p in hp_set
                ))
                if key not in seen:
                    seen.add(key)
                    unique.append(hp_set)
            except TypeError:
                logger.warning("Could not deduplicate hyperparameter set, skipping")
                continue
        return unique

    def get_runs_for_task_with_components(self, components: list[dict], task_id) -> list | None:
        """Retrieves OpenML runs for a task that contain the specified components."""
        runs_df = openml.runs.list_runs(
            offset=300, task=[task_id], output_format='dataframe', size=1000
        )
        if runs_df.empty:
            logger.info("No runs found for task %s", task_id)
            return None

        matching_runs = []
        for run_id in runs_df['run_id']:
            try:
                run = openml.runs.get_run(run_id)
                flow = openml.flows.get_flow(run.flow_id)
                if self.contains_component(flow, components):
                    matching_runs.append(run)
            except Exception as e:
                logger.debug("Error retrieving run %s: %s", run_id, e)
                continue

        return matching_runs or None

    def get_best_parameter_settings_from_runs(self, runs, metric='predictive_accuracy',
                                               num_candidates=12) -> list:
        """Extracts parameter settings from the top-performing runs."""
        sorted_runs = sorted(
            runs,
            key=lambda r: r.evaluations.get(metric, float('-inf')),
            reverse=True,
        )[:num_candidates]

        if not sorted_runs:
            logger.info("No runs found for metric %s", metric)
            return []

        return [run.parameter_settings for run in sorted_runs]

    def parse_to_component_instance(self, hyperparameter_set, components_with_label) -> Candidates:
        """Parses a hyperparameter set into Candidate protobuf messages."""
        component_details = self._get_component_details(hyperparameter_set)
        instances = self._create_component_instances(
            hyperparameter_set, components_with_label, component_details
        )

        candidate_protos = []
        for i, instance in enumerate(instances):
            candidate_protos.append(Candidate(
                componentDescription=instance.json(),
                shareOfTrainingInstances=0.80,
                id=i + 1,
            ))
        return Candidates(candidate=candidate_protos, runId=0.0)

    def generate_candidates(self, hyperparameter_sets: list, components_with_label: list) -> Candidates:
        """Generates candidates from multiple hyperparameter sets."""
        all_candidates = []
        for hp_set in hyperparameter_sets:
            result = self.parse_to_component_instance(hp_set, components_with_label)
            all_candidates.extend(result.candidate)
        return Candidates(candidate=all_candidates, runId=1.0)

    def evaluate_candidates(self, candidates: Candidates) -> EvaluationReport:
        return self.eval_stub.evaluateCandidates(candidates)

    def _get_component_details(self, hyperparameter_set) -> dict:
        details = {}
        for param in hyperparameter_set:
            if isinstance(param, dict):
                comp_id = param['oml:component']
                if comp_id not in details:
                    flow = openml.flows.get_flow(comp_id)
                    details[comp_id] = flow.name
        return details

    def _create_component_instances(self, hyperparameter_set, components_with_label,
                                     component_details) -> list:
        instances = {}
        for param in hyperparameter_set:
            comp_id = param['oml:component']
            comp_name = component_details.get(comp_id)
            if not comp_name:
                continue

            normalized = comp_name.split('.')[-1]
            param_values = {
                p['oml:name']: p['oml:value'].strip('"')
                for p in hyperparameter_set if p['oml:component'] == comp_id
            }
            matching = next(
                (c for c in components_with_label if c['name'].split('.')[-1] == normalized),
                None,
            )
            if not matching:
                continue

            key = (comp_id, tuple(sorted(param_values.items())))
            if key not in instances:
                component = Component(
                    name=matching['name'],
                    providedInterface=matching['providedInterface'],
                    requiredInterface=matching['requiredInterface'],
                    parameters=matching.get('parameters', []),
                )
                instances[key] = component.create_component_instance(parameterValues=param_values)
            else:
                instances[key].parameterValues.update(param_values)

        return list(instances.values())
