from rest_framework import status
from rest_framework.test import APITestCase
from django.urls import reverse

from node_app.models import Node
from node_app.factories import NodeFactory


class CreateNodeViewTests(APITestCase):
    def setUp(self):
        self.url = reverse("create-node")

    def test_create_new_node_returns_201(self):
        payload = {"name": "TestNode"}
        response = self.client.post(self.url, data=payload, format='json')

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["name"], payload["name"])
        self.assertTrue(Node.objects.filter(name="TestNode").exists())

    def test_create_existing_node_returns_200(self):
        NodeFactory(name="TestNode")

        response = self.client.post(self.url, data={"name": "TestNode"}, format='json')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["name"], "TestNode")
        self.assertEqual(Node.objects.filter(name="TestNode").count(), 1)

    def test_missing_name_returns_400(self):
        response = self.client.post(self.url, data={}, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("name", response.data)

    def test_empty_name_returns_400(self):
        response = self.client.post(self.url, data={"name": ""}, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("name", response.data)
