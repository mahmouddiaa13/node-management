from rest_framework import status
from rest_framework.test import APITestCase
from django.urls import reverse

from node_app.models import Node, Edge
from node_app.factories import NodeFactory


class FindPathViewTests(APITestCase):
    def setUp(self):
        self.url = reverse("find-path")
        self.node_a = NodeFactory(name="A")
        self.node_b = NodeFactory(name="B")
        self.node_c = NodeFactory(name="C")

    def test_find_existing_path(self):
        Edge.objects.create(from_node=self.node_a, to_node=self.node_b)
        Edge.objects.create(from_node=self.node_b, to_node=self.node_c)

        response = self.client.get(
            self.url, data={"from": "A", "to": "C"}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["path"], ["A", "B", "C"])

    def test_find_path_missing_node_returns_404(self):
        response = self.client.get(self.url, data={"from": "A", "to": "Z"})
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_find_path_not_connected_returns_null(self):
        NodeFactory(name="Z")
        response = self.client.get(self.url, data={"from": "A", "to": "Z"})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIsNone(response.data["path"])
