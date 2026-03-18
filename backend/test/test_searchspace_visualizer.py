import unittest
import json
from backend.searchspace_visualisation.searchspace_visualizer import SearchspaceVisualizer
from backend.test.test_optimizer import test_request_candidates


class testSearchspaceVisualizer(unittest.TestCase):
    def setUp(self):
        search_space, self.repo = test_request_candidates.get_test_searchspace()
        self.search_space = search_space.components
        self.search_space_name = search_space.nameOfSearchSpace
        label = "interface_c"
        self.visualizer = SearchspaceVisualizer(searchspace=self.search_space, name_of_searchspace=self.search_space_name, label=label)

    def test_get_visualisation(self):
        visualisation = self.visualizer.get_visualisation()
        interface_graph =  visualisation['interface_graph']
        edges = interface_graph['edges']
        self.assertEquals(6, len(edges))
        self.assertEquals(4, visualisation['nr_of_components'])
        for edge in visualisation['component_graph']['edges']:
            #{"from":id_from, "to":id_to}
            from_node = next((comp for comp in self.repo.components if comp.name == edge['from']), None)
            self.assertTrue(from_node, 'there should be a node that id meant for this edge')
            to_node = next((comp for comp in self.repo.components if comp.name == edge['to']), None)
            self.assertTrue(to_node, 'there should be a node that id meant for this edge')
            possible_subcomponents = [
                component.name
                for interface in from_node.requiredInterface
                for component in self.repo.create_label_repo(interface['name']).components
            ]
            self.assertIn(to_node.name, possible_subcomponents)
        visualizer2 = SearchspaceVisualizer(searchspace=self.search_space, name_of_searchspace=self.search_space_name, label="interface_b")
        visualisation2 = visualizer2.get_visualisation()
        self.assertEquals(1, visualisation2['nr_of_components'])
