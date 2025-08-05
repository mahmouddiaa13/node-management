from rest_framework import status
from rest_framework.test import APITestCase
from django.urls import reverse

from node_app.models import Node, Edge
from node_app.factories import NodeFactory


class ConnectNodesViewTests(APITestCase):
    def setUp(self):
        self.url = reverse("connect-nodes")
        self.node_a = NodeFactory(name="A")
        self.node_b = NodeFactory(name="B")

    def test_connect_nodes_successfully(self):
        payload = {"from_node": "A", "to_node": "B"}
        response = self.client.post(self.url, data=payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(
            Edge.objects.filter(from_node=self.node_a, to_node=self.node_b).exists()
        )

    def test_duplicate_connection_returns_200(self):
        Edge.objects.create(from_node=self.node_a, to_node=self.node_b)

        response = self.client.post(
            self.url, data={"from_node": "A", "to_node": "B"}, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_connect_self_returns_400(self):
        payload = {"from_node": "A", "to_node": "A"}
        response = self.client.post(self.url, data=payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_connect_with_missing_node_returns_404(self):
        payload = {"from_node": "A", "to_node": "Unknown"}
        response = self.client.post(self.url, data=payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
