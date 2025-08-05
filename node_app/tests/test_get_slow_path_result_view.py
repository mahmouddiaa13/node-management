from django.urls import reverse
from rest_framework.test import APITestCase
from rest_framework import status
from node_app.models import Node, TaskRegistry, TaskStatus
from node_app.factories import NodeFactory
from unittest.mock import patch
from uuid import uuid4


class GetSlowPathResultViewTests(APITestCase):
    def setUp(self):
        self.node_from = NodeFactory(name="X")
        self.node_to = NodeFactory(name="Y")
        self.task_id = str(uuid4())

        self.registry = TaskRegistry.objects.create(
            task_id=self.task_id,
            from_node=self.node_from,
            to_node=self.node_to,
            status=TaskStatus.PENDING
        )

        self.url = reverse("get-slow-path-result")

    def test_returns_404_for_unregistered_task_id(self):
        """Should return 404 if task_id is not in TaskRegistry."""
        response = self.client.get(self.url + "?task_id=non-existent-id")
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    @patch("node_app.views.AsyncResult")
    def test_returns_pending_status_when_task_not_ready(self, mock_result):
        """Should return task status as PENDING if Celery task is not ready."""
        mock_result.return_value.status = "PENDING"
        mock_result.return_value.ready.return_value = False
        mock_result.return_value.result = None

        response = self.client.get(self.url + f"?task_id={self.task_id}")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["status"], "PENDING")

    @patch("node_app.views.AsyncResult")
    def test_returns_completed_status_with_result_when_ready(self, mock_result):
        """Should return COMPLETED status with result if task is finished."""
        mock_result.return_value.status = "SUCCESS"
        mock_result.return_value.ready.return_value = True
        mock_result.return_value.result = ["X", "Z", "Y"]

        response = self.client.get(self.url + f"?task_id={self.task_id}")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["status"], "COMPLETED")
        self.assertEqual(response.data["result"], ["X", "Z", "Y"])
