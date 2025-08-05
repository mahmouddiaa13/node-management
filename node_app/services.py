from collections import deque
from node_app.models import Node, Edge
from django.db.models import Prefetch
from rest_framework.exceptions import ValidationError, NotFound
import logging

class NodeService:

    def __init__(self, from_name: str, to_name: str):
        self.from_name = from_name
        self.to_name = to_name
        self.logger = logging.getLogger(__name__)
        self.LOG_PREFIX = "[NodeService]"

    def find_path(self):
        try:
            from_node = Node.objects.prefetch_related(
                Prefetch("edges", queryset=Edge.objects.select_related("to_node"))
            ).get(name=self.from_name)

            to_node = Node.objects.get(name=self.to_name)
        except Node.DoesNotExist:
            self.logger.error(f"{self.LOG_PREFIX} One or both nodes not found: from='{self.from_name}', to='{self.to_name}'")
            raise NotFound("One or both nodes not found.")

        if from_node == to_node:
            return [from_node.name]

        visited = set()
        queue = deque([(from_node, [from_node.name])])

        node_edges_cache = {
            from_node.id: list(from_node.edges.all())
        }

        while queue:
            current_node, path = queue.popleft()
            visited.add(current_node.id)

            # Use cached edges or fetch with optimized query
            if current_node.id not in node_edges_cache:
                node_edges_cache[current_node.id] = list(
                    Edge.objects.filter(from_node=current_node).select_related("to_node")
                )

            for edge in node_edges_cache[current_node.id]:
                next_node = edge.to_node
                if next_node.id in visited:
                    continue
                if next_node == to_node:
                    return path + [next_node.name]
                visited.add(next_node.id)
                queue.append((next_node, path + [next_node.name]))

        return None

    def get_nodes_by_name(self):
        from_node = Node.objects.filter(name=self.from_name).first()
        to_node = Node.objects.filter(name=self.to_name).first()

        if not from_node or not to_node:
            self.logger.error(f"{self.LOG_PREFIX} One or both nodes not found: from='{self.from_name}', to='{self.to_name}'")
            raise NotFound("One or both nodes not found")

        return from_node, to_node

    def can_connect_nodes(self,):
        if self.from_name == self.to_name:
            self.logger.warning(f"{self.LOG_PREFIX} Rejected self-connection attempt for node '{self.from_name}'")
            raise ValidationError("Cannot connect a node to itself.")