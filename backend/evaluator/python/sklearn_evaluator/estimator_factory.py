import importlib


def create_estimator_from_top_component(componentDescription: dict):
    """
    :param componentDescription: Dictionary (created originally from a JSON file) of the component description,
    :return: a dictionary of components for the pipeline {"name": obj instance}
    """
    componentList: list = []
    topLevelComponentFullName = componentDescription["component"]["name"]
    topLevelModule = importlib.import_module(topLevelComponentFullName.rsplit('.', 1)[0])
    topLevelComponentName = topLevelComponentFullName.rsplit('.', 1)[1]
    _topLevelComponentConstructor = getattr(topLevelModule, topLevelComponentName)
    for key in componentDescription["satisfactionOfRequiredInterfaces"]:
        componentList.insert(0, satisfyRequiredInterfaces(componentDescription["satisfactionOfRequiredInterfaces"][key]))
    topLevelComponentInstance = _topLevelComponentConstructor(*componentList)
    for parameter in componentDescription["parameterValues"]:
        set_parameter(topLevelComponentInstance, parameter, componentDescription["parameterValues"][parameter])
    return topLevelComponentInstance


def satisfyRequiredInterfaces(componentDescription: dict):
    if componentDescription == {}:
        return
    componentFullName = componentDescription["component"]["name"]
    module = importlib.import_module(componentFullName.rsplit('.', 1)[0])
    componentName = componentFullName.rsplit('.', 1)[-1]
    _componentConstructor = getattr(module, componentName)
    if componentName == "f_classif":
        return _componentConstructor
    satisfactionList = []
    for key in componentDescription["satisfactionOfRequiredInterfaces"]:
        satisfactionList.insert(0, satisfyRequiredInterfaces(componentDescription["satisfactionOfRequiredInterfaces"][key]))
    component_instance = None
    if satisfactionList == []:
        component_instance = _componentConstructor()
    else:
        component_instance = _componentConstructor(*satisfactionList)
    for parameter in componentDescription["parameterValues"]:
        set_parameter(component_instance, parameter, componentDescription["parameterValues"][parameter])
    return component_instance


def set_parameter(instance: object, parameter: str, param_value: str):
    param_value = str(param_value)
    if param_value == 'True':
        param_value = True
    elif param_value == 'False':
        return False
    elif param_value.isdigit():
        param_value = int(param_value)
    elif param_value.replace('.', '', 1).isdigit() and param_value.count('.') < 2:
        param_value = float(param_value)
    else:
        pass
    try:
        setattr(instance, parameter, param_value)
    except:
        print("%s could not be set for %s, probably type conversion error, parameter is still standard value" %(instance, parameter))


def get_obj_instance(fully_qualified_name):
    module_name = importlib.import_module(fully_qualified_name.rsplit('.', 1)[0])
    object_name = fully_qualified_name.rsplit('.', 1)[1]
    object_caller = getattr(module_name, object_name)
    return object_caller


def bind_parameters(parameter_dict, prediction, prediction_proba, targets):
    bound_dict = {k: match(v, prediction, prediction_proba, targets) for k, v in parameter_dict.items()}
    return bound_dict


def match(variable_name_string, prediction, prediction_proba, targets):
    match variable_name_string:
        case 'prediction':
            return prediction
        case 'predict_proba':
            return prediction_proba
        case 'targets':
            return targets
        case 'True':
            return True
        case 'False':
            return False
        case _:
            return variable_name_string
