import json
import os


def getSearchSpace(pathToSearchSpace):
    """
    :param pathToSearchSpace: the path from project root to the json file that contains the searchspace description
    :return:string containing json description of all components of the searchspace and all labels in the searchspace
    """
    pathHead = os.path.split(pathToSearchSpace)[0]
    labels = set()
    searchSpace = []
    with open(pathToSearchSpace, 'r') as j:
        component = json.load(j)
        if "components" in component:
            components = component["components"]
            if components:
                providedInterfaces = components[0]["providedInterface"]
                if providedInterfaces:
                    labels.update(providedInterfaces)
                    labels.add(component["components"][0]["name"])
                    searchSpace.append(json.dumps(component))
        if "include" in component:
            for path in component["include"]:
                subSearchSpace, subLabels = getSearchSpace(os.path.join(pathHead, path))
                searchSpace += subSearchSpace
                labels = labels.union(subLabels)
    return searchSpace, labels

# todo unused method
'''
if __name__ == "__main__":
    searchspacePath = "db/data/sklearn-classification.json"
    searchspacePath = "db/data/multi_label_classification/meka/mlplan-meka.json"
    c = getSearchSpace(searchspacePath)[0]
    print(c)
'''

