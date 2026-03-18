from abc import abstractmethod

from backend.meta_learner.meta_learner_service import MetaLearnerService
from db.interface_pb2 import SearchSpaceRequest, SearchSpace


class SearchSpaceReductionService(MetaLearnerService):
    """
    Base service for search space reduction.
    Subclasses implement the strategy for pruning low-performing components.
    """

    @abstractmethod
    def getReducedSearchSpace(self, request: SearchSpaceRequest, context=None) -> SearchSpace:
        """Returns a reduced search space with unpromising components removed."""
