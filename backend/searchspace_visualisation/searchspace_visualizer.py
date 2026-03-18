from pathlib import Path


from backend.optimizer.python.datastructures import Repository, Component
from backend.searchspace_visualisation import vis_translator
from backend.searchspace_visualisation.visualisation_graph import Nodes_and_Edges, Node, Edge

delimiter = ":"

class SearchspaceVisualizer:
    repo: Repository
    provided_interface_to_components_dict = {}
    interface_graph: Nodes_and_Edges = None
    component_graph: Nodes_and_Edges = None

    def __init__(self, searchspace, name_of_searchspace, label: str):
        self.repo = Repository.parse_strings(searchspace, name_of_searchspace)
        self.label = label
        self.components = filter_repo_for_label(self.repo, self.label)

    def get_visualisation(self):
        self._init_provided_interface_to_components_dict()
        visualisation_dict = {
            "interface_graph": vis_translator.translate_nodes_edges_to_vis_jsons(self.get_interface_graph()),
            "nr_of_components": len(self.components),
            "component_graph": vis_translator.translate_nodes_edges_to_vis_jsons(self.get_component_graph()),
            "label": self.label,
            "components": list(map(lambda component: {"name":component.name}, self.components))
        }
        return visualisation_dict

    def _init_provided_interface_to_components_dict(self):
        labels = set(interface for comp in self.components for interface in comp.providedInterface)
        for label in labels:
            self.provided_interface_to_components_dict[label] = self.repo.create_label_repo(label).components

    def get_interface_graph(self):
        if self.interface_graph: return self.interface_graph
        if not self.provided_interface_to_components_dict: self._init_provided_interface_to_components_dict()
        _nodes = []
        _edges = []
        for interface in self.provided_interface_to_components_dict:
            _nodes.append(_create_interface_node(interface))
        for component in self.components:
            _component_node = _create_component_node(component)
            _nodes.append(_component_node)

            for req_i in component.requiredInterface:
                _edges.append(Edge(_component_node, _create_interface_node(req_i['name'])))
            for prov_i in component.providedInterface:
                _edges.append(Edge(_create_interface_node(prov_i), _component_node))

        self.interface_graph = Nodes_and_Edges(_edges, _nodes)
        return self.interface_graph

    def get_component_graph(self):
        if self.component_graph: return self.component_graph
        if not self.provided_interface_to_components_dict: self._init_provided_interface_to_components_dict()

        _nodes = []
        _edges = []
        for component in self.components:
            _component_node = _create_component_node(component)
            _nodes.append(_component_node)

            for req_i in component.requiredInterface:
                if req_i['name'] in self.provided_interface_to_components_dict:
                    for subcomponent in self.provided_interface_to_components_dict[req_i['name']]:
                        _edges.append(Edge(_component_node, _create_component_node(subcomponent)))
                else:
                    subcomponent = self.repo.get_component_with_name(req_i['name'])
                    _edges.append(Edge(_component_node, _create_component_node(subcomponent)))
        self.component_graph = Nodes_and_Edges(_edges, _nodes)
        return self.component_graph

def _create_component_node(component: Component) -> Node:
    node = Node()
    node.name = component.name
    node.identifier = component.name
    node.component = component
    return node

def _create_interface_node(interface_id: str) -> Node:
    node = Node()
    node.name = interface_id
    node.identifier = interface_id
    return node

def filter_repo_for_label(repo, label:str):
    components_from_label = []
    root = Component(name="root", providedInterface=["root"], requiredInterface=[{"id":"root_label", "name":label}],
                     required=[], parameters=[])
    non_added_components = [root]
    while non_added_components:
        component = non_added_components.pop(0)
        if not component in components_from_label:
            if component.requiredInterface:
                for required_interface in component.requiredInterface:
                    interface_name = required_interface['name']
                    possible_subcomponents = repo.create_label_repo(interface_name).components
                    for subcomponent in possible_subcomponents:
                        if not subcomponent.name in components_from_label and not subcomponent in non_added_components:
                            non_added_components.append(subcomponent)
            components_from_label.append(component)
    components_from_label.remove(root)
    return components_from_label

