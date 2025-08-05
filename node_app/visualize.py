import networkx as nx
import matplotlib.pyplot as plt
from .models import Node, Edge

def visualize_graph():
    G = nx.DiGraph()

    for node in Node.objects.all():
        G.add_node(node.name)

    for edge in Edge.objects.all():
        G.add_edge(edge.from_node.name, edge.to_node.name)

    plt.figure(figsize=(10, 6))
    nx.draw(G, with_labels=True, node_color='skyblue', edge_color='gray', node_size=3000, font_size=12, arrows=True)
    plt.title("Graph Visualization")
    plt.show()