from django.db import models

from .choices import TaskStatus


class BaseModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class Node(BaseModel):
    name = models.CharField(max_length=100, unique=True)


class Edge(BaseModel):
    from_node = models.ForeignKey(Node, related_name='edges', on_delete=models.CASCADE)
    to_node = models.ForeignKey(Node, related_name='incoming_edges', on_delete=models.CASCADE)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['from_node', 'to_node'], name='unique_edge')
        ]


class TaskRegistry(BaseModel):
    task_id = models.CharField(max_length=255, unique=True)
    from_node = models.ForeignKey(Node, related_name='from_tasks', on_delete=models.CASCADE)
    to_node = models.ForeignKey(Node, related_name='to_tasks', on_delete=models.CASCADE)
    result = models.JSONField(null=True, blank=True)
    status = models.CharField(
        max_length=32,
        choices=TaskStatus.choices,
        default=TaskStatus.PENDING
    )

    def __str__(self):
        return f"{self.task_id} ({self.from_node.name} → {self.to_node.name})"
