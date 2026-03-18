from pathlib import Path
from backend.optimizer.python.datastructures import Repository, Component, NumericalParameter, CategorialParameter, \
    LabelRepository

"""
Generates a bnf grammar for a given label and repository
"""


def start_grammar(label: str, repo: Repository):
    """
    1. Adds all components with matching label to a list
    2. Generates the start rule, which contains all components as nonterminals
    3. Calls the create method, which creates the required grammar rules for the components and for all required
       interfaces
    """
    label_repo = repo.create_label_repo(label)
    component_names = list()
    comp_names = list()
    all_components = list()
    # searches all components that provide the desired label
    for component in label_repo.components:
        component_name = _get_component_name(component.name)
        all_components.append(component)
        comp_names.append(component_name)
        component_names.append({component_name: component})
    _get_start_rule(label, component_names)
    create(all_components, comp_names, repo)


def create(all_components: list, component_names, repo):
    """Creates the required grammar rules for the components and for all required interfaces"""
    for comp in all_components:
        requ_interfaces = comp.requiredInterface
        create_comp_rules(comp)
        if requ_interfaces:
            for requ_comp in requ_interfaces:
                start_grammar(requ_comp['name'], repo)


def create_comp_rules(comp: Component):
    """
    Generates all other rules except the start rule

    Rules:
    start rule: Contains all components as nonterminals (generated in start_grammar)
    comp_overview_rule: Rule with terminal name and the non-terminals of the required interfaces or parameters
    component_rule: With name as terminal and parameters as nonterminal
    comp_overview_rule: The components with names as terminals and non-terminals of the required interfaces and paramters
    dependency rules: When components have dependencies there are extra rules that handle this
    terminal_rules: Is a list of all rules that which contains the rules of the parameter
    """
    rules = list()

    # nonterminal component e.g. RandomForestClassifier
    nonterminal_name = _get_component_name(comp.name)
    _get_name_str(comp.name)
    parameters = _get_parameters(comp)
    requ_interfaces = _get_required(comp)
    rules.append(create_comp_overview_rule(
        comp, parameters, requ_interfaces, False))

    parameter_rule_list = list()
    nonterminal_dependencie_rule = ""

    # all parameters become terminals
    if comp.parameters:
        deps = comp.extract_dependencies()
        if deps == {}:
            parameter_rule_list = _get_terminals(
                comp, nonterminal_name)
        # dependencies have a different rule structure
        else:
            component_rule = create_comp_overview_rule(
                comp, parameters, requ_interfaces, True)
            component_rule, parameter_rule_list, nonterminal_dependencie_rule = _active_dependencies(comp,
                                                                                                     component_rule,
                                                                                                     nonterminal_name,
                                                                                                     deps)

            rules[0] = component_rule + "}"
    if nonterminal_dependencie_rule != "":
        rules.append(nonterminal_dependencie_rule)
    rules.extend(parameter_rule_list)
    for rule in rules:
        _write_in_bnf_file(rule)


def _get_terminals(comp: Component, nonterminal_name: str) -> str:
    """
    Creates the terminal rule for the components without dependencies
    """
    terminal_rules = list()
    for param in comp.parameters:
        _, terminal_param_rule, categorial_param_rule = _get_parameter_rule2(
            param, "", nonterminal_name)

        terminal_rules.append(terminal_param_rule)
        terminal_rules.append(categorial_param_rule)
    terminal_rules = [terminal for terminal in terminal_rules if terminal]
    return terminal_rules


def _get_parameter_rule2(param: NumericalParameter | CategorialParameter, component_rule,
                         nonterminal_name: str):
    """
    Generates rules for numerical parameters and material parameters
    """
    nonterminal_param = nonterminal_name + "." + param.name
    # add the parameters as nonterminals
    component_rule = _add_nonterminal(
        component_rule, nonterminal_param)

    if isinstance(param, NumericalParameter):
        if str(param.type) == 'int':
            param_type = "random.randint"
        else:
            param_type = "random.uniform"
        terminal_param_rule = _get_first_rule_part(nonterminal_param, " [") + param.name + ": " + \
                              param_type + "(" + str(param.min) + ", " + str(param.max) + \
                              ")" + "]"
        categorial_param_rule = ""

    elif isinstance(param, CategorialParameter):
        value_list = param.values
        categorial_param = nonterminal_param + ".categorial"
        terminal_param_rule = _get_first_rule_part(nonterminal_param, " [") + \
                              _add_nonterminal(param.name + ":", categorial_param) + \
                              _add_symbol("]", "")

        categorial_param_rule = _get_first_rule_part(
            categorial_param, "")

        j = 0
        for value in value_list:
            categorial_param_rule = _add_symbol(
                categorial_param_rule, value)
            if j != len(value_list) - 1:
                categorial_param_rule = _add_symbol(
                    categorial_param_rule, " | ")
            j = j + 1

    return component_rule, terminal_param_rule, categorial_param_rule


def _active_dependencies(comp: Component, component_rule: str, nonterminal_name: str, deps: dict) -> str:
    """
    Creates the rule for the components with dependencies. Thereby the grammar divides whether dependencys is True
    or False and thus there are two choices.
    """
    parameter_rule_list = list()
    nonterminal_dependencie_rule = ""
    for param in comp.parameters:
        # normal parameter without dependencies
        if param.name != deps["name_post"] and param.name != deps["name_pre"]:

            component_rule, terminal_param_rule, categorial_param_rule = _get_parameter_rule2(
                param, component_rule, nonterminal_name)
            parameter_rule_list.append(terminal_param_rule)
            parameter_rule_list.append(categorial_param_rule)

        # don't want two dependencies names in rule
        elif param.name == deps["name_pre"]:

            nonterminal_deps = nonterminal_name + "." + \
                               deps.get('name_post') + "." + \
                               deps.get('name_pre') + ".dependencies"
            # add the parameters as nonterminals
            component_rule = _add_nonterminal(
                component_rule, nonterminal_deps)

            nonterminal_deps_active = _add_symbol(
                nonterminal_deps, ".active")
            nonterminal_deps_not_active = _add_symbol(
                nonterminal_deps, ".not_active")
            # get a rule that gives the selection of use dependency or not
            nonterminal_dependencie_rule = _get_first_rule_part(nonterminal_deps, "") + \
                                           _add_nonterminal("", nonterminal_deps_active) + \
                                           _add_nonterminal(" |", nonterminal_deps_not_active)

            terminal_deps_not_active_rules = _get_first_rule_part(
                nonterminal_deps_not_active, "")
            terminal_deps_active_rules = _get_first_rule_part(
                nonterminal_deps_active, "")

            # the values of the parameters -> we need values from value_pre and value_post
            for i in range(0, len(param.values)):
                # add values as terminals and use normal values for name_post
                if param.values[i] != deps.get('value_pre'):
                    terminal_deps_not_active_rules = _add_symbol(terminal_deps_not_active_rules + "[" +
                                                                 deps.get('name_pre') + ": ",
                                                                 param.values[i] + "]")

                    if i != len(param.values) - 2 and param.values[i] != param.values[len(param.values) - 1]:
                        terminal_deps_not_active_rules = _add_symbol(
                            terminal_deps_not_active_rules, " | ")
                # dependeny is True
                else:

                    terminal_deps_active_rules = _add_symbol(
                        terminal_deps_active_rules + "[" + deps.get('name_pre') + ": ", param.values[i] + "]")
                    nonterminal_param = _add_symbol(
                        nonterminal_name + ".", deps.get('name_post') + ".deps")
                    terminal_deps_active_rules = _add_nonterminal(
                        terminal_deps_active_rules, nonterminal_param)
                    parameter_rule_list.append(terminal_deps_active_rules)

                    # write name_post.deps rule
                    categorial_param = nonterminal_param + ".categorial"
                    deps_rule = _get_first_rule_part(nonterminal_param, " [" + deps.get('name_post')) + \
                                _add_nonterminal(": ", categorial_param) + \
                                _add_symbol("]", "")
                    deps_categorial_rule = _get_first_rule_part(
                        categorial_param, "")
                    urlist_len = len(deps.get('value_post')) - 1
                    for index, value in enumerate(deps.get('value_post')):
                        deps_categorial_rule += _add_symbol(
                            " ", value)
                        if index != urlist_len:
                            deps_categorial_rule = _add_symbol(
                                deps_categorial_rule, " | ")

                    parameter_rule_list.append(deps_rule)
                    parameter_rule_list.append(deps_categorial_rule)

            # for first acesss not deps active
            nonterminal_param = _add_symbol(
                nonterminal_name + ".", deps.get('name_post'))
            terminal_deps_not_active_rules = _add_nonterminal(
                terminal_deps_not_active_rules, nonterminal_param)
            parameter_rule_list.append(terminal_deps_not_active_rules)

            for par in comp.parameters:
                if par.name == deps["name_post"]:
                    rule, terminal_param_rule, categorial_param_rule = _get_parameter_rule2(
                        par, component_rule, nonterminal_name)
                    parameter_rule_list.append(terminal_param_rule)
                    parameter_rule_list.append(categorial_param_rule)

    return component_rule, parameter_rule_list, nonterminal_dependencie_rule


def create_comp_overview_rule(comp, parameters: list, requ_interfaces: list, deps: bool):
    """
    Generates the rule of the components with names as terminals and non-terminals of the required interfaces and paramters
    """
    nonter_name = _get_component_name(comp.name)
    name = _get_name_str(comp.name)

    comp_overview_rule = "<" + nonter_name + ">" + " ::= {" + name

    requ_name_list = list()
    requ_str_list = list()
    for requ in requ_interfaces:
        # change requ.name
        requ_id = requ['id']
        nonter_requ_name = "<" + requ['name'] + ">"
        one_requ_str = _get_requ_names(requ_id, nonter_requ_name)
        requ_str_list.append(one_requ_str)
        nonter_requ = "<" + nonter_name + "." + requ['name'] + ">"
        requ_name_list.append(nonter_requ)

    requ_str = _get_required_str(requ_str_list)
    comp_overview_rule += " " + requ_str
    if not deps:
        par_name_list = list()
        for par in parameters:
            nonter_par = "<" + nonter_name + "." + par.name + ">"
            par_name_list.append(nonter_par)
            comp_overview_rule += " " + nonter_par
        comp_overview_rule += "}"
    return comp_overview_rule


def _get_parameters(comp: Component):
    parameters = list()
    for par in comp.parameters:
        parameters.append(par)
    return parameters


def _get_required(comp):
    requ_interfaces = list()
    for requ in comp.requiredInterface:
        requ_interfaces.append(requ)
    return requ_interfaces


def _get_first_rule_part(nonterminal_name: str, terminal_name: str) -> str:
    return "<{0}> ::= {1}".format(nonterminal_name, terminal_name)


def _add_nonterminal(first_part: str, nonterminal: str) -> str:
    return "{0} <{1}>".format(first_part, nonterminal)


def _add_symbol(first_part: str, symbol) -> str:
    return "{0}{1}".format(first_part, symbol)


def _get_start_rule(label: str, component_names: list):
    start_rule = _get_first_rule_part(label, "")

    for i in range(0, len(component_names)):
        # nonterminal component e.g. RandomForestClassifier
        nonterminal_name = list(component_names[i].keys())[0]
        start_rule = _add_nonterminal(
            start_rule, nonterminal_name)  # creates the start line

        if i != len(component_names) - 1:
            start_rule = _add_symbol(start_rule, " |")
    _write_in_bnf_file(start_rule)
    return start_rule


def _write_terminal_param_rule(parameter_rule: list):
    for rule in parameter_rule:
        _write_in_bnf_file(rule)


def _get_component_name(component_name) -> dict:
    split_word = '.'
    for _ in component_name:
        if split_word in component_name:
            component_name = component_name.partition(split_word)[2]
    return component_name


def _get_component_dict(label_repo: LabelRepository) -> list:
    """
    Returns a list of dict with the nonterminal names of components as keys and the components as values
    """
    component_names = list()
    for component in label_repo.components:
        split_word = '.'
        component_name = component.name
        for value in component.name:
            if split_word in component_name:
                component_name = component_name.partition(split_word)[2]
        component_names.append({component_name: component})
    return component_names


def _get_requiredInterfaces_nonterminals(comp: Component, component_rule: str, repo: Repository) -> str:
    """
    Add all required Interfaces in the component_rule
    """
    # all requiredInterfaces become nonterminals
    for required in comp.requiredInterface:
        _get_component_name(required['name'])
        component_rule = _add_nonterminal(
            component_rule, required['name'])

        start_grammar(required['name'], repo)

    return component_rule


def _write_in_bnf_file(rule: str):
    """
    Writes a rule in the .bnf file
    """
    path = Path(__file__).parent.parent / "grammars/searchspace.bnf"
    with open(
            path,
            'r+') as bnf_file:

        for line in bnf_file:
            # rule already exist in bnf
            if rule in line:
                break
        else:
            bnf_file.write(rule + "\n")
    bnf_file.close()


def _merge_one_comp() -> str:
    merged_comp = ""
    return '{' + merged_comp + '}'


def _get_name_str(name: str) -> str:
    return '[name: ' + name + ']'


def _get_requ_names(id: str, value: str):
    return '(' + id + ';' + value + ')'


def _get_required_str(required: list) -> str:
    str = '[required: '
    for requ_str in required:
        str += " " + requ_str
    return str + ']'


def _get_param_str(name: str, value: str) -> str:
    return '[' + name + ': ' + value + ']'
