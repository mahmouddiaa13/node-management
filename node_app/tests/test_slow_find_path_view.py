from django.urls import reverse
from rest_framework.test import APITestCase
from rest_framework import status
from unittest.mock import patch

from node_app.models import Node, TaskRegistry, TaskStatus
from node_app.factories import NodeFactory


class SlowFindPathViewTests(APITestCase):
    def setUp(self):
        self.node_a = NodeFactory(name="A")
        self.node_b = NodeFactory(name="B")
        self.url = reverse("slow-find-path")

    def test_missing_query_params(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("from", str(response.data))

    def test_nodes_not_found(self):
        response = self.client.get(self.url + "?from=UnknownA&to=UnknownB")
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertIn("not found", str(response.data).lower())

    @patch("node_app.views.async_find_path.delay")
    def test_valid_request_registers_task(self, mock_delay):
        mock_delay.return_value.id = "mock-task-id-123"
        response = self.client.get(self.url + f"?from={self.node_a.name}&to={self.node_b.name}")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["task_id"], "mock-task-id-123")

        task = TaskRegistry.objects.get(task_id="mock-task-id-123")
        self.assertEqual(task.from_node, self.node_a)
        self.assertEqual(task.to_node, self.node_b)
        self.assertEqual(task.status, TaskStatus.PENDING)
