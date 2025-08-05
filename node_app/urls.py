from django.urls import path
from .views import *

urlpatterns = [
    path("create-node/", CreateNodeView.as_view(), name="create-node"),
    path("connect-nodes/", ConnectNodesView.as_view(), name="connect-nodes"),
    path("find-path/", FindPathView.as_view(), name="find-path"),
    path("slow-find-path/", SlowFindPathView.as_view(), name="slow-find-path"),
    path("get-slow-path-result/", GetSlowPathResultView.as_view(), name="get-slow-path-result"),
]
