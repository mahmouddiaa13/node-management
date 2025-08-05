from rest_framework import serializers
from .models import Node


class NodeSerializer(serializers.ModelSerializer):
    class Meta:
        model = Node
        fields = ['id', 'name']


class NodeCreateSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=100)


class ConnectNodesSerializer(serializers.Serializer):
    from_node = serializers.CharField(max_length=100)
    to_node = serializers.CharField(max_length=100)


class FindPathResponseSerializer(serializers.Serializer):
    path = serializers.ListField(
        child=serializers.CharField(),
        allow_null=True,
        help_text="List of node names in the path or null if no path found"
    )


class SlowFindPathResponseSerializer(serializers.Serializer):
    task_id = serializers.CharField(help_text="Celery task ID used to retrieve the result")


class GetSlowPathResultResponseSerializer(serializers.Serializer):
    status = serializers.CharField()
    result = serializers.ListField(
        child=serializers.CharField(),
        required=False,
        allow_null=True,
        help_text="The path as a list of node names or null if no path found"
    )
