"""
PEP+ GraphQL Schema
Aggregates all queries and mutations for the PEP+ module
"""
import graphene
from .gql_queries import Query as BaseQuery
from .gql_mutations import Mutation
from .global_search import GlobalSearchMixin
from .upstream_search import UpstreamSearchMixin
from .dashboard_summary import DashboardSummaryMixin


class Query(BaseQuery, GlobalSearchMixin, UpstreamSearchMixin, DashboardSummaryMixin, graphene.ObjectType):
    pass


# Export the Query and Mutation classes for openIMIS to discover
__all__ = ['Query', 'Mutation']
