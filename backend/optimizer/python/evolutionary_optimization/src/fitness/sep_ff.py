from fitness.base_ff_classes.base_ff import base_ff
from evolutionary_optimizer import EvolutionOptimizer
from backend.optimizer.python.datastructures import Repository
from pathlib import Path
from time import sleep
import json


class sep_ff(base_ff):
    """
    Basic fitness function template for writing new fitness functions. This
    basic template inherits from the base fitness function class, which
    contains various checks and balances.

    Note that all fitness functions must be implemented as a class.

    Note that the class name must be the same as the file name.

    Important points to note about base fitness function class from which
    this template inherits:

      - Default Fitness values (can be referenced as "self.default_fitness")
        are set to NaN in the base class. While this can be over-written,
        PonyGE2 works best when it can filter solutions by NaN values.

      - The standard fitness objective of the base fitness function class is
        to minimise fitness. If the objective is to maximise fitness,
        this can be over-written by setting the flag "maximise = True".

    """
    # The base fitness function class is set up to minimise fitness.
    # However, if you wish to maximise fitness values, you only need to
    # change the "maximise" attribute here to True rather than False.
    # Note that if fitness is being minimised, it is not necessary to
    # re-define/overwrite the maximise attribute here, as it already exists
    # in the base fitness function class.
    maximise = True

    def __init__(self):
        """
        All fitness functions which inherit from the bass fitness function
        class must initialise the base class during their own initialisation.
        """
        with open(Path('fitness/sep_repo.json')) as json_file:
            repo_link = json.load(json_file)
        repo = Repository.parse_file(Path(repo_link))
        self.optimizer = EvolutionOptimizer(repo)

        # Initialise base fitness function class.
        super().__init__()

    def evaluate(self, ind, **kwargs):
        """
        Default fitness execution call for all fitness functions. When
        implementing a new fitness function, this is where code should be added
        to evaluate target phenotypes.

        There is no need to implement a __call__() method for new fitness
        functions which inherit from the base class; the "evaluate()" function
        provided here allows for this. Implementing a __call__() method for new
        fitness functions will over-write the __call__() method in the base
        class, removing much of the functionality and use of the base class.

        :param ind: An individual to be evaluated.
        :param kwargs: Optional extra arguments.
        :return: The fitness of the evaluated individual.
        """
        comp_inst = self.optimizer.convert(ind.phenotype)
        # sleep(10)

        comp_json = comp_inst.json()
        with open(Path('fitness/comp_inst.json'), 'w') as json_file:
            json_file.write(comp_json)

        content = False
        while True:
            with open(Path('fitness/sep_feedback.json')) as json_file:
                score = json.load(json_file)
                print("Current score in evaluate:", score)
                if score != -1:
                    print("Score ist valid:", score)
                    content = True
                else:
                    print("Evaluate is waiting...")
                    # comp_inst_recieved = ComponentInstance.parse_raw(loaded_str)
            if content:
                with open(Path('fitness/sep_feedback.json'), 'w') as json_file:
                    json.dump(-1, json_file)
                return score
            sleep(0.05)
