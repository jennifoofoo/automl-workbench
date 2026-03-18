from backend.optimizer.python.datastructures import Component


class Node:
    # display name
    name: str
    # unique/identifier
    identifier: str
    component: Component | None

    def __eq__(self, other):
        if not isinstance(other, Node): return False
        return self.identifier == other.identifier

    def __hash__(self):
        return hash(self.identifier)


class Edge:
    parent: Node
    child: Node

    def __init__(self, parent: Node, child: Node):
        self.parent = parent
        self.child = child

    def __hash__(self):
        return hash((self.parent, self.child))

    def __eq__(self, other):
        if not isinstance(other, Edge): return False
        return self.parent.identifier == other.parent.identifier and self.child.identifier == other.child.identifier



class Nodes_and_Edges:
    edges: [Edge]
    nodes: [Node]

    def __init__(self, edges, nodes):
        self.edges = set(edges)
        self.nodes = set(nodes)
