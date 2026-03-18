from graphlib import TopologicalSorter, CycleError
from collections import OrderedDict
import logging

from ConfigSpace import EqualsCondition, OrConjunction, ConfigurationSpace, Categorical, Integer, Float, \
    ForbiddenInClause, ForbiddenAndConjunction, InCondition, LessThanCondition, \
    GreaterThanCondition, AndConjunction
from ConfigSpace.hyperparameters import Hyperparameter

from backend.optimizer.python import datastructures
from backend.optimizer.python.datastructures import Repository, Component, Dependency
delimiter: str = ":"

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class InvalidSearchSpaceForSmacException(Exception):
    def __init__(self, message):
        self.message = message
    """configuration of the search space seems to not fit to the requirements for SMAC, f.e. if there is a loop in the
    dependencies"""

def powerset(given_list):
    length = len(given_list)
    powerset_list = []
    for i in range(1 << length):
        powerset_list.append([given_list[j] for j in range(length) if (i & (1 << j))])
    return powerset_list


def filter_list(value_list, values_to_be_filtered):
    return list(filter(lambda value: value not in values_to_be_filtered, value_list))


def intersect_lists(lists_list):
    if not lists_list:
        return []
    intersected_set = set.intersection(*map(set,lists_list))
    return list(intersected_set)


def sort_dependencies(dependencies: [Dependency]) -> [str]:
    dependency_graph = {}
    for dep in dependencies:
        if dep.pre.parameter.name not in dependency_graph:
            dependency_graph[dep.pre.parameter.name] = []
        if dep.post.parameter.name not in dependency_graph:
            dependency_graph[dep.post.parameter.name] = [dep.pre.parameter.name]
        else:
            dependency_graph[dep.post.parameter.name].append(dep.pre.parameter.name)
    try:
        sorter = TopologicalSorter(dependency_graph)
        topological_parameter_order = list(sorter.static_order())
    except CycleError:
        raise InvalidSearchSpaceForSmacException("There is a cycle in the dependencies of your searchspace, they cannot be processed.")
        # todo oder hier weitermachen?
    deps_sorted_by_post = OrderedDict()
    for param_name in topological_parameter_order:
        deps_sorted_by_post[param_name] = []
    for dep in dependencies:
        deps_sorted_by_post[dep.post.parameter.name].append(dep)
    return deps_sorted_by_post






class RepoToConfigspaceTranslator():
    repo: Repository
    configuration_space: ConfigurationSpace
    label: str
    _used_components = [Component]
    alternate_parameter_names_due_to_dependency = {}

    def __init__(self):
        self.configuration_space = ConfigurationSpace()
        self._used_components = []
        self.label_repositories = {}
        self._interface_to_parameters_requiring_interface_dict = {}
        self._component_conditional_parameters_dict = {}

    # takes a parameter of a component (datastructures) and returns a hyperparameter of configspace.
    def turn_to_config_space_parameter(self, parameter, component_name) -> Hyperparameter:
        default = parameter.default
        if parameter.type == "cat":
            default = str(default)
            items = list(set(parameter.values))
            return Categorical(name=(component_name + delimiter + parameter.name), items=items, default=default)
        elif parameter.type == "boolean":
            if isinstance(default, bool):
                if default:
                    default = "true"
                else:
                    default = "false"
            return Categorical(component_name + delimiter + parameter.name, ["true", "false"], default=default)
        elif parameter.type == "int":
            default = int(default)
            return Integer(component_name + delimiter + parameter.name, bounds=(parameter.min, parameter.max),
                           default=default)
        elif parameter.type == "double":
            default = float(default)
            return Float(name=(component_name + delimiter + parameter.name), bounds=(parameter.min, parameter.max),
                         default=default)

    def _get_components_providing_interface(self, interface_name) -> [Component]:
        if interface_name not in self.label_repositories:
            label_repo = self.repo.create_label_repo(interface_name).components
            if not label_repo:
                raise InvalidSearchSpaceForSmacException(
                    f"no component provides the interface {interface_name} required by a component")
            self.label_repositories[interface_name] = label_repo
            return label_repo
        else:
            return self.label_repositories[interface_name]

    def _add_to_interface_parameter_list(self, interface_name, parameter):
        if interface_name not in self._interface_to_parameters_requiring_interface_dict:
            self._interface_to_parameters_requiring_interface_dict[interface_name] = [parameter]
        else:
            self._interface_to_parameters_requiring_interface_dict[interface_name].append(parameter)

    def _create_interface_parameter(self, component_name, required_interface):
        interface_name = required_interface['name']
        names_of_possible_subcomponents = list(
            map(lambda component: component.name, self._get_components_providing_interface(interface_name)))
        interface_parameter = Categorical(component_name + delimiter + required_interface['id'],
                                          names_of_possible_subcomponents)
        self._add_to_interface_parameter_list(interface_name, interface_parameter)
        return interface_parameter

    def _integrate_dependencies(self, deps: [Dependency], component: Component):
        if len(deps) < 1:
            return
        else:
            sorted_deps = sort_dependencies(deps)
            for post_parameter_name in sorted_deps:
                double_deps_on_same_post_parameter = []
                non_double_deps_on_this_parameter = []
                for dep in sorted_deps[post_parameter_name]:
                    if not dep.pre.is_range and not dep.post.is_range:
                        non_double_deps_on_this_parameter.append(dep)
                    else:
                        double_deps_on_same_post_parameter.append(dep)
                if double_deps_on_same_post_parameter: # wait kann ich das nicht auch... überspringen wenn es nur eine ist? ne, ich brauche trotzdem den anderen parameter.
                    self.alternate_parameter_names_due_to_dependency[component.name + delimiter + post_parameter_name] = []
                    for subset in powerset(double_deps_on_same_post_parameter): #ne das stimmt. kann es sein dass ich hier eigentlich was anderes bräuchte. also dass hier eigentlich double_deps_on_this hingehört.
                        self._handle_subset_dependency(subset, double_deps_on_same_post_parameter, component.name) #todo hier einsteigen
                # after the others so the new parameters will be considered
                for dep in non_double_deps_on_this_parameter:
                    clauses = self._make_forbidden_clauses(dep, component.name)
                    self.configuration_space.add_forbidden_clauses(clauses) # also hier kommt das mit dem

    def _handle_subset_dependency(self, subset, relevant_deps: [Dependency], param_prefix):
        if not subset:
            # the normal parameter
            subset_parameter = self.configuration_space[param_prefix + delimiter + relevant_deps[0].post.parameter.name]
        else:
            subset_parameter = self._make_subset_parameter(subset, param_prefix)
            self.configuration_space.add_hyperparameter(subset_parameter)
            (self.alternate_parameter_names_due_to_dependency[param_prefix + delimiter + relevant_deps[0].post.parameter.name]
             .append(subset_parameter.name))
            

        subset_constraints = []
        for dep in subset:
            subset_constraints.append(self._make_fulfilled_dependency_constraint(dep, subset_parameter, param_prefix))
        for dep in filter_list(relevant_deps, subset):
            subset_constraints.append(self._make_not_fulfilled_dependency_constraint(dep, subset_parameter, param_prefix))
        condition = subset_constraints.pop()
        for next_condition in subset_constraints:
            condition = AndConjunction(condition, next_condition)

        self.configuration_space.add_condition(condition)

    def _make_not_fulfilled_dependency_constraint(self, dep, dep_param, component_name):
        parent_param = self.configuration_space[component_name + delimiter + dep.pre.parameter.name]
        if dep.pre.is_range:
            return self._make_pre_out_of_bounds_constraint(parent_param, dep_param, component_name, dep.pre.min, dep.pre.max)
        else:
            return self._make_cat_not_fulfilled_dependency_constraint(parent_param, dep_param, component_name, dep.pre.cat_values)

    def _make_fulfilled_dependency_constraint(self, dep, dep_param, component_name):
        parent_param = self.configuration_space[component_name + delimiter + dep.pre.parameter.name]
        if dep.pre.is_range:
            return self._make_pre_within_bounds_constraint(parent_param, dep_param, component_name, dep.pre.min, dep.pre.max)
        else:
            return self._make_cat_fulfilled_dependency_constraint(parent_param, dep_param, component_name, dep.pre.cat_values)

    def _make_cat_fulfilled_dependency_constraint(self, parent_param, dep_param, component_name, cat_values):
        constraint = InCondition(dep_param, parent_param, cat_values)
        if (component_name + delimiter + parent_param.name) in self.alternate_parameter_names_due_to_dependency:
            for alternate_param_name in self.alternate_parameter_names_due_to_dependency[component_name + delimiter + parent_param.name]:
                alt_param = self.configuration_space[alternate_param_name]
                constraint = OrConjunction(constraint, InCondition(dep_param, alt_param, intersect_lists([cat_values, alt_param.choices])))
        return constraint

    def _make_cat_not_fulfilled_dependency_constraint(self, parent_param, dep_param, component_name, cat_values):
        non_fulfilling_cat_values = filter_list(parent_param.choices, cat_values)
        return self._make_cat_fulfilled_dependency_constraint(parent_param, dep_param, component_name, non_fulfilling_cat_values)

    def _make_subset_parameter(self, deps: [Dependency], param_prefix):
        if not deps:
            return

        parameter = deps[0].post.parameter
        param_name = param_prefix + delimiter + parameter.name + delimiter + "alternate_for_requirements_regarding"

        for dep in deps:
            param_name = param_name + delimiter + dep.pre.parameter.name

        if deps[0].post.is_range:
            upper_bound = min(list(map(lambda dep : dep.post.max, deps)))
            lower_bound = max(list(map(lambda dep : dep.post.min, deps)))
            # upper_bound < lower_bound -> non-allowed configuration, will be covered through
            if upper_bound < lower_bound or upper_bound == lower_bound:
                return Categorical(name=param_name, items=[lower_bound])
            elif parameter.type == "double":
                return Float(name=param_name, bounds=(lower_bound, upper_bound))
            else:
                return Integer(name=param_name, bounds=(lower_bound, upper_bound))
        else:
            return Categorical(name = param_name, items=intersect_lists(list(map(lambda dep: dep.post.cat_values, deps))))

    # helper function for make pre within bounds
    def _make_constrain_on_cs_param_within_bounds(self, parent_param, child_param, minimum, maximum):
        less_cond = LessThanCondition(child_param, parent_param, maximum)
        greater_cond = GreaterThanCondition(child_param, parent_param, minimum)
        equal_min_cond = EqualsCondition(child_param, parent_param, minimum)
        equal_max_cond = EqualsCondition(child_param, parent_param, maximum)
        on_range_cond = OrConjunction(equal_min_cond, equal_max_cond)
        in_range_cond = AndConjunction(less_cond, greater_cond)
        return OrConjunction(in_range_cond, on_range_cond)

    # helper function for activate if pre out of bounds
    def _make_constrain_on_cs_param_out_of_bounds(self, parent_param, child_param, maximum, minimum): #dep.pre.max und dep.pre.min.
        less_cond = None
        greater_cond = None
        if minimum >= parent_param.lower and minimum < parent_param.upper:
            less_cond = LessThanCondition(child_param, parent_param, minimum)
            # else it will be fulfilled every time.
        if maximum <= parent_param.upper and maximum > parent_param.lower:
            greater_cond = GreaterThanCondition(child_param, parent_param, maximum)
        if less_cond and greater_cond:
            return OrConjunction(less_cond, greater_cond)
        elif less_cond:
            return less_cond
        elif greater_cond:
            return greater_cond
        else:
            # the parent parameter has its value space in a range that is outside the bounds anyway, but we need a constraint
            # in order to activate the child if necessary.
            return LessThanCondition(child_param, parent_param, parent_param.upper)

    # checks for alternate parameters for pre
    def _make_pre_within_bounds_constraint(self, parent_param, child_param, component_name, lower_bound, upper_bound):
        dep_constraint = self._make_constrain_on_cs_param_within_bounds(parent_param, child_param, lower_bound, upper_bound)
        if parent_param.name in self.alternate_parameter_names_due_to_dependency:
            for alternate_name in self.alternate_parameter_names_due_to_dependency[parent_param.name]:
                alt_cs_pre_param = self.configuration_space[alternate_name]
                minimum = min(max(lower_bound, alt_cs_pre_param.lower), alt_cs_pre_param.upper)
                maximum = max(min(upper_bound, alt_cs_pre_param.upper), alt_cs_pre_param.lower)
                new_constraint = self._make_constrain_on_cs_param_within_bounds(alt_cs_pre_param, child_param, maximum, minimum)
                dep_constraint = OrConjunction(dep_constraint, new_constraint)
        return dep_constraint

    def _make_pre_out_of_bounds_constraint(self, parent_param, child_param, component_name, lower_bound, upper_bound): #dep.pre.min and dep.pre.max
        dep_constraint = self._make_constrain_on_cs_param_out_of_bounds(parent_param, child_param, upper_bound, lower_bound)
        if parent_param.name in self.alternate_parameter_names_due_to_dependency:
            for alternate_name in self.alternate_parameter_names_due_to_dependency[parent_param.name]:
                alt_cs_pre_param = self.configuration_space[alternate_name]
                new_constraint = self._make_constrain_on_cs_param_out_of_bounds(alt_cs_pre_param, child_param, upper_bound, lower_bound)
                if new_constraint:
                    dep_constraint = OrConjunction(dep_constraint, new_constraint)
                else:
                    # the parent parameters value space is already always fulfilling the being out of bounds. -> wie mache ich hier also dass dann der parameter einfach direkt aktiviert ist?
                    pass
        return dep_constraint

    def _make_forbidden_clauses(self, dependency: Dependency, component_name) \
            -> [ForbiddenAndConjunction]:
        if dependency.pre.parameter.type == "double" or dependency.post.parameter.type == "double":
            raise Exception("double parameters need to be constrained via constraints not forbidden clauses")

        if (component_name + delimiter + dependency.pre.parameter.name) in self.alternate_parameter_names_due_to_dependency:
            alternate_pre_param_names = self.alternate_parameter_names_due_to_dependency[component_name + delimiter + dependency.pre.parameter.name]
        else:
            alternate_pre_param_names = []

        pre_clauses = []
        if dependency.pre.is_range:
            #cannot be double because that has been checked, range is only possible with int or double ->  type == int
            pre_values = list(range(dependency.pre.min, dependency.pre.max))
            pre_clauses.append(ForbiddenInClause(self.configuration_space[component_name + delimiter + dependency.pre.parameter.name],
                                                 pre_values))
            for alternate_param_name in alternate_pre_param_names:
                cs_alternate_param = self.configuration_space[alternate_param_name]
                pre_values = list(range(max(dependency.pre.min, cs_alternate_param.lower),
                                        min(dependency.pre.max, cs_alternate_param.upper)))
                if pre_values:
                    pre_clauses.append(ForbiddenInClause(cs_alternate_param, pre_values))
                else:
                    print(f"[ATTENTION] there is a dependency {dependency} that is ignored in the component {component_name} for the"
                          f" parameter {alternate_param_name}, because the conditions on {alternate_param_name} should make it impossible "
                          f"for the post condition to be met.")
                    # if there are no options, i assume that there are dependencies within the parameters bounding this one, otherwise the searchspace would not make sense.

        else:
            pre_values = dependency.pre.cat_values
            pre_clauses.append(ForbiddenInClause(self.configuration_space[component_name + delimiter + dependency.pre.parameter.name],
                                                 pre_values))
            for alternate_param_name in alternate_pre_param_names:
                cs_alternate_param = self.configuration_space[alternate_param_name]
                pre_values = intersect_lists([dependency.pre.cat_values, cs_alternate_param.choices])
                if pre_values:
                    pre_clauses.append(ForbiddenInClause(cs_alternate_param, pre_values))
                else:
                    print(f"[ATTENTION] there is a dependency {dependency} that is ignored in the component {component_name} for the"
                          f" parameter {alternate_param_name}, because the conditions on {alternate_param_name} should make it impossible "
                          f"for the post condition to be met.")
                    # if there are no options, i assume that there are dependencies within the parameters bounding this one, otherwise the searchspace would not make sense.

        alternate_post_param_names = []
        if (component_name + delimiter + dependency.post.parameter.name) in self.alternate_parameter_names_due_to_dependency:
            alternate_post_param_names = self.alternate_parameter_names_due_to_dependency[component_name + delimiter + dependency.post.parameter.name]
        post_clauses = []

        if dependency.post.is_range:
            forbidden_values = (list(range(dependency.post.parameter.min, dependency.post.min)).extend(
                (list(range(dependency.post.max, dependency.post.parameter.max)))))
            for alt_post_param_name in alternate_post_param_names:
                cs_alternate_param = self.configuration_space[alt_post_param_name]
                alt_forbidden_values = filter_list(list(range(cs_alternate_param.lower, cs_alternate_param.upper)),
                                                        list(range(dependency.post.parameter.min, dependency.post.parameter.max)))
                if alt_forbidden_values:
                    post_clauses.append(ForbiddenInClause(cs_alternate_param, alt_forbidden_values))
                else:
                    print(f"[ATTENTION] there is a dependency {dependency} that is ignored in the component {component_name} for the"
                          f" parameter {cs_alternate_param}, because the conditions on {cs_alternate_param} should make it impossible "
                          f"for the post condition to be met.")
        elif dependency.post.parameter.type == "int":
            forbidden_values = list(filter(lambda value: value not in dependency.post.cat_values,
                                           list(range(int(dependency.post.parameter.min), int(dependency.post.parameter.max)))))
            for alternate_param_name in alternate_post_param_names:
                cs_alternate_param = self.configuration_space[alternate_param_name]
                if hasattr(cs_alternate_param, "choices"):
                    alt_forbidden_values = filter_list(cs_alternate_param.choices, dependency.post.cat_values)
                else:
                    alt_forbidden_values = list(filter(lambda value: value not in dependency.post.cat_values,
                                                   list(range(cs_alternate_param.lower, cs_alternate_param.upper))))
                if alt_forbidden_values:
                    post_clauses.append(ForbiddenInClause(cs_alternate_param, alt_forbidden_values))
                else:
                    print(f"[ATTENTION] there is a dependency {dependency} that is ignored in the component {component_name} for the"
                          f" parameter {cs_alternate_param}, because the conditions on {cs_alternate_param} should make it impossible "
                          f"for the post condition to be met.")
        else:
            forbidden_values = list(filter(lambda value: value not in dependency.post.cat_values,
                                           dependency.post.parameter.values))
            for alternate_param_name in alternate_post_param_names:
                cs_alternate_param = self.configuration_space[alternate_param_name]
                alt_forbidden_values = list(filter(lambda value: value not in dependency.post.cat_values,
                                                   cs_alternate_param.choices))
                if alt_forbidden_values:
                    post_clauses.append(ForbiddenInClause(cs_alternate_param, alt_forbidden_values))
                else:
                    print(f"[ATTENTION] there is a dependency {dependency} that is ignored in the component {component_name} for the"
                          f" parameter {cs_alternate_param}, because the conditions on {cs_alternate_param} should make it impossible "
                          f"for the post condition to be met.")

        post_clause = ForbiddenInClause(self.configuration_space[component_name + delimiter + dependency.post.parameter.name],
                                        forbidden_values)
        post_clauses.append(post_clause)

        and_conjunctions = []
        for pre_clause in pre_clauses:
            for post_clause in post_clauses:
                and_conjunctions.append(ForbiddenAndConjunction(pre_clause, post_clause))
        return and_conjunctions

    def translate_repo_to_configspace(self, repository, label) -> (ConfigurationSpace, [str]):
        self.label = label
        self.repo = repository

        components_providing_label_interface = self._get_components_providing_interface(self.label)
        names_possible_root_components = list(
            map(lambda subcomponent: subcomponent.name, components_providing_label_interface))
        root_parameter = Categorical("root", names_possible_root_components)
        self.configuration_space.add_hyperparameter(root_parameter)
        logging.info("ConfigurationSpace Hyperparameters nach Hinzufügen der Komponente:")


        for hyperparameter in self.configuration_space.get_hyperparameters():
            logging.info(f"- {hyperparameter.name}: {hyperparameter}")
            
        if "sklearn.ensemble.RandomForestClassifier:n_estimators" not in [hp.name for hp in self.configuration_space.get_hyperparameters()]:
            logging.info("n_estimators was not added to the ConfigurationSpace!")
        self._add_to_interface_parameter_list(self.label, root_parameter)

        non_added_components = components_providing_label_interface
        while len(non_added_components) > 0:

            component = non_added_components.pop(0)
            _component_parameters = []
            # adding the normal parameters
            if component.parameters:
                for parameter in component.parameters:
                    logging.info(f"Processing parameter: {parameter.name} for component: {component.name}")
                    if not (hasattr(parameter, 'min') & hasattr(parameter, 'max')) or parameter.min != parameter.max:
                        _component_parameters.append(self.turn_to_config_space_parameter(parameter, component.name))
                    else:
                        logging.info(f"Skipped parameter: {parameter.name} for component: {component.name} because min == max")

            if component.requiredInterface:
                for required_interface in component.requiredInterface:
                    _component_parameters.append(self._create_interface_parameter(component.name, required_interface))

                    # adding components that are newly used to be added to the searchspace
                    for subcomponent in self._get_components_providing_interface(required_interface['name']):
                        if (subcomponent not in self._used_components) and (subcomponent not in non_added_components):
                            non_added_components.append(subcomponent)

            self.configuration_space.add_hyperparameters(_component_parameters)

            if component.dependencies is not None and len(component.dependencies) > 0:
                deps = datastructures.extract_dependencies(component)
                self._integrate_dependencies(deps, component)
                if self.alternate_parameter_names_due_to_dependency.keys:
                    already_conditioned_parameters = list(map(lambda param_name : self.configuration_space[param_name]
                                                              ,list(self.alternate_parameter_names_due_to_dependency.keys())))
                    _component_parameters = filter_list(_component_parameters, already_conditioned_parameters)

            self._component_conditional_parameters_dict[component.name] = _component_parameters
            self._used_components.append(component)

        for component in self._used_components:
            for child_parameter in self._component_conditional_parameters_dict[component.name]:
                _equal_conditions = []
                provided_interfaces = component.providedInterface
                provided_interfaces.append(component.name)
                for provided_interface in provided_interfaces:  # self.label
                    if provided_interface in self._interface_to_parameters_requiring_interface_dict:  # yes.
                        for parent_parameter in self._interface_to_parameters_requiring_interface_dict[
                            provided_interface]:
                            _equal_conditions.append(EqualsCondition(child_parameter, parent_parameter, component.name))
                if component.name == self.label:
                    _equal_conditions.append(EqualsCondition(child_parameter, root_parameter, component.name))
                if len(_equal_conditions) == 1:
                    self.configuration_space.add(_equal_conditions[0])
                elif len(_equal_conditions) > 1:
                    self.configuration_space.add_condition(OrConjunction(*_equal_conditions))
        return self.configuration_space, self.alternate_parameter_names_due_to_dependency
