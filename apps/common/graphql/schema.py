"""The one GraphQL schema: every app's queries (its schema.py Query) and mutations (its views.py Mutation) merged.
Add an app to module_classes to expose it."""
import importlib

import strawberry
from django.conf import settings
from strawberry.extensions import DisableIntrospection, MaxAliasesLimiter, MaxTokensLimiter, QueryDepthLimiter

module_classes = [
    ("apps.accounts", "Query", "Mutation"),
    ("apps.core_auth", "Query", "Mutation"),
    ("apps.audit", "Query", None),
]

query_classes = []
mutation_classes = []

for module_name, query_class_name, mutation_class_name in module_classes:
    query_class = getattr(importlib.import_module(f"{module_name}.schema"), query_class_name, None)
    if query_class:
        query_classes.append(query_class)

    if mutation_class_name:
        mutation_class = getattr(importlib.import_module(f"{module_name}.views"), mutation_class_name, None)
        if mutation_class:
            mutation_classes.append(mutation_class)


@strawberry.type
class Query(*query_classes):
    pass


@strawberry.type
class Mutation(*mutation_classes):
    pass


_extensions = [
    MaxAliasesLimiter(max_alias_count=15),
    MaxTokensLimiter(max_token_count=1000),
    QueryDepthLimiter(max_depth=10),
]

if not settings.GRAPHQL_INTROSPECTION:
    _extensions.insert(0, DisableIntrospection())

schema = strawberry.Schema(query=Query, mutation=Mutation, extensions=_extensions)
