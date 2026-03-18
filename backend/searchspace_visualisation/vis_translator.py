from backend.searchspace_visualisation.visualisation_graph import Nodes_and_Edges

def to_vis_edge(id_from, id_to):
    return {"from":id_from, "to":id_to}

def translate_nodes_edges_to_vis_jsons(graph: Nodes_and_Edges):
    nodes = list(map(_to_vis_node_dict, graph.nodes))
    edges = list(map(lambda edge: to_vis_edge(edge.parent.identifier, edge.child.identifier), graph.edges))
    return {
        'nodes': nodes,
        'edges': edges
    }

def _to_vis_node_dict(node):
    return {
        'id':node.identifier,
        'label':node.name
    }