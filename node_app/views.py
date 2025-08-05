from .choices import TaskStatus
from .models import Node, Edge, TaskRegistry
from .serializers import NodeSerializer, NodeCreateSerializer, ConnectNodesSerializer, SlowFindPathResponseSerializer, \
    FindPathResponseSerializer, GetSlowPathResultResponseSerializer
from .services import NodeService
from .tasks import async_find_path
from celery.result import AsyncResult

from rest_framework.exceptions import ValidationError, NotFound
from django.core.cache import cache
import logging
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi
from django.db import IntegrityError

logger = logging.getLogger(__name__)


class CreateNodeView(APIView):
    """
    POST /api/create-node/

    Creates a new node with the specified unique name.

    - If a node with the name already exists, returns it with 200 OK.
    - If a new node is created, returns it with 201 Created.
    - Node names must be globally unique.
    """

    @swagger_auto_schema(
        request_body=NodeCreateSerializer,
        responses={
            status.HTTP_201_CREATED: NodeSerializer,
            status.HTTP_200_OK: NodeSerializer,
        }
    )
    def post(self, request):
        LOG_PREFIX = "[CreateNodeView]"
        logger.info(f"{LOG_PREFIX} Incoming request payload: {request.data}")
        serializer = NodeCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        name = serializer.validated_data['name']
        node, created = Node.objects.get_or_create(name=name)

        if created:
            logger.info(f"{LOG_PREFIX} Created new node: '{name}' (ID: {node.id})")
            response_status = status.HTTP_201_CREATED
        else:
            logger.info(f"{LOG_PREFIX} Node already exists: '{name}' (ID: {node.id})")
            response_status = status.HTTP_200_OK

        return Response(NodeSerializer(node).data, status=response_status)


class ConnectNodesView(APIView):

    @swagger_auto_schema(
        request_body=ConnectNodesSerializer,
        responses={
            status.HTTP_201_CREATED: "Nodes connected successfully.",
            status.HTTP_200_OK: "Nodes already connected.",
            status.HTTP_400_BAD_REQUEST: "Validation error",
            status.HTTP_404_NOT_FOUND: "One or both nodes not found"
        }
    )
    def post(self, request):
        LOG_PREFIX = "[ConnectNodesView]"
        logger.info(f"{LOG_PREFIX} Incoming request payload: {request.data}")

        serializer = ConnectNodesSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        from_name = serializer.validated_data['from_node']
        to_name = serializer.validated_data['to_node']

        node_service = NodeService(from_name, to_name)

        node_service.can_connect_nodes()
        from_node, to_node = node_service.get_nodes_by_name()


        if Edge.objects.filter(from_node=from_node, to_node=to_node).exists():
            logger.info(f"{LOG_PREFIX} Already connected: '{from_name}' → '{to_name}'")
            return Response(
                {"detail": f"Node '{from_name}' is already connected to '{to_name}'."},
                status=status.HTTP_200_OK
            )

        Edge.objects.create(from_node=from_node, to_node=to_node)
        logger.info(f"{LOG_PREFIX} Created edge: '{from_name}' → '{to_name}'")

        logger.info(f"{LOG_PREFIX} Cache cleared due to new connection.")
        
        return Response(
            {"detail": f"Node '{from_name}' successfully connected to '{to_name}'."},
            status=status.HTTP_201_CREATED
        )


class FindPathView(APIView):
    """
    GET /api/find-path/?from=<name>&to=<name>

    Finds a path between two nodes (if any).

    - Returns a list of node names if a path exists.
    - Returns `null` if no path is found.
    - Returns 404 if either node doesn't exist.
    """

    @swagger_auto_schema(
        manual_parameters=[
            openapi.Parameter('from', openapi.IN_QUERY, type=openapi.TYPE_STRING, required=True),
            openapi.Parameter('to', openapi.IN_QUERY, type=openapi.TYPE_STRING, required=True),
        ],
        responses={
            status.HTTP_200_OK: FindPathResponseSerializer,
            status.HTTP_404_NOT_FOUND: "One or both nodes not found",
            status.HTTP_400_BAD_REQUEST: "Missing query parameters"
        }
    )
    def get(self, request):
        LOG_PREFIX = "[FindPathView]"

        from_name = request.query_params.get('from')
        to_name = request.query_params.get('to')

        logger.info(f"{LOG_PREFIX} Incoming request: from='{from_name}' to='{to_name}'")

        if not from_name or not to_name:
            logger.warning(f"{LOG_PREFIX} Missing query parameters")
            raise ValidationError("'from' and 'to' query parameters are required.")

        node_service = NodeService(from_name, to_name)
        path = node_service.find_path()

        if path:
            logger.info(f"{LOG_PREFIX} Found path: {' → '.join(path)}")
        else:
            logger.info(f"{LOG_PREFIX} No path found from '{from_name}' to '{to_name}'")

        serializer = FindPathResponseSerializer(data={"path": path})
        serializer.is_valid(raise_exception=True)

        return Response(serializer.data, status=status.HTTP_200_OK)


class SlowFindPathView(APIView):
    """
    GET /api/slow-find-path/?from=<name>&to=<name>

    Asynchronously finds a path between two nodes.
    """

    LOG_PREFIX = "[SlowFindPathView]"

    @swagger_auto_schema(
        manual_parameters=[
            openapi.Parameter('from', openapi.IN_QUERY, type=openapi.TYPE_STRING, required=True),
            openapi.Parameter('to', openapi.IN_QUERY, type=openapi.TYPE_STRING, required=True),
        ],
        responses={
            status.HTTP_200_OK: SlowFindPathResponseSerializer,
            status.HTTP_400_BAD_REQUEST: "Missing or invalid query parameters",
            status.HTTP_404_NOT_FOUND: "One or both nodes not found"
        }
    )
    def get(self, request):
        from_name = request.query_params.get("from")
        to_name = request.query_params.get("to")

        logger.info(f"{self.LOG_PREFIX} Received async pathfinding request: from='{from_name}', to='{to_name}'")

        if not from_name or not to_name:
            logger.warning(f"{self.LOG_PREFIX} Missing query parameters")
            raise ValidationError("'from' and 'to' query parameters are required.")

        from_node = Node.objects.filter(name=from_name).first()
        to_node = Node.objects.filter(name=to_name).first()

        if not from_node or not to_node:
            logger.error(f"{self.LOG_PREFIX} One or both nodes not found: '{from_name}' → '{to_name}'")
            raise NotFound("One or both nodes not found.")

        task = async_find_path.delay(from_name, to_name)

        try:
            TaskRegistry.objects.create(
                task_id=task.id,
                from_node=from_node,
                to_node=to_node,
                status=TaskStatus.PENDING
            )
            logger.info(f"{self.LOG_PREFIX} Registered task_id='{task.id}' in TaskRegistry.")
        except IntegrityError:
            logger.warning(f"{self.LOG_PREFIX} Task ID '{task.id}' already exists in TaskRegistry.")

        serializer = SlowFindPathResponseSerializer(data={"task_id": task.id})
        serializer.is_valid(raise_exception=True)

        logger.info(f"{self.LOG_PREFIX} Returning task ID: {task.id}")
        return Response(serializer.data, status=status.HTTP_200_OK)




class GetSlowPathResultView(APIView):
    """
    GET /api/get-slow-path-result/?task_id=<uuid>

    Retrieves the result of a previously submitted asynchronous path-finding task.
    """

    LOG_PREFIX = "[GetSlowPathResultView]"

    @swagger_auto_schema(
        manual_parameters=[
            openapi.Parameter('task_id', openapi.IN_QUERY, type=openapi.TYPE_STRING, required=True),
        ],
        responses={
            status.HTTP_200_OK: GetSlowPathResultResponseSerializer,
            status.HTTP_400_BAD_REQUEST: "Missing or invalid task ID",
            status.HTTP_404_NOT_FOUND: "No task found with the given ID"
        }
    )
    def get(self, request):
        task_id = request.query_params.get('task_id')
        logger.info(f"{self.LOG_PREFIX} Incoming request with task_id='{task_id}'")

        if not task_id:
            logger.warning(f"{self.LOG_PREFIX} Missing 'task_id' parameter")
            raise ValidationError("'task_id' query parameter is required.")

        # Check if task is registered
        task_entry = TaskRegistry.objects.filter(task_id=task_id).select_related("from_node", "to_node").first()
        if not task_entry:
            logger.warning(f"{self.LOG_PREFIX} Task ID '{task_id}' not registered")
            raise NotFound("No task found with the given ID.")

        # Try Cache First
        cache_key = f"task_result:{task_id}"
        cached = cache.get(cache_key)
        if cached:
            logger.info(f"{self.LOG_PREFIX} Returning cached result for task {task_id}")
            serializer = GetSlowPathResultResponseSerializer(data=cached)
            serializer.is_valid(raise_exception=True)
            return Response(serializer.data)

        # Check DB if completed
        if task_entry.status == TaskStatus.COMPLETED and task_entry.result is not None:
            logger.info(f"{self.LOG_PREFIX} Returning result from DB for task {task_id}")
            data = {"status": "COMPLETED", "result": task_entry.result}
            cache.set(cache_key, data, timeout=60 * 60 * 24)  # Cache again for 1 day
            serializer = GetSlowPathResultResponseSerializer(data=data)
            serializer.is_valid(raise_exception=True)
            return Response(serializer.data)

        # Fall back to Celery result
        result = AsyncResult(task_id)

        if result.status == 'PENDING' and result.result is None:
            logger.warning(f"{self.LOG_PREFIX} Celery task unknown or not yet started: {task_id}")
            return Response({"status": "PENDING", "result": None})

        if result.ready():
            logger.info(f"{self.LOG_PREFIX} Task {task_id} completed (via Celery) with result: {result.result}")
            data = {"status": "COMPLETED", "result": result.result}
            TaskRegistry.objects.filter(task_id=task_id).update(
                result=result.result,
                status=TaskStatus.COMPLETED,
            )
            cache.set(cache_key, data, timeout=60 * 60 * 24)
        else:
            logger.info(f"{self.LOG_PREFIX} Task {task_id} still in progress")
            data = {"status": result.status, "result": None}

        serializer = GetSlowPathResultResponseSerializer(data=data)
        serializer.is_valid(raise_exception=True)
        return Response(serializer.data)

