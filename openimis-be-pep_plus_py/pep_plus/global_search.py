import graphene
from django.db.models import Q


class GlobalSearchResultGQLType(graphene.ObjectType):
    type = graphene.String(required=True)
    id = graphene.String(required=True)
    uuid = graphene.String()
    label = graphene.String(required=True)
    sublabel = graphene.String()


class GlobalSearchMixin(graphene.ObjectType):
    global_search = graphene.List(
        GlobalSearchResultGQLType,
        term=graphene.String(required=True),
        types=graphene.List(graphene.String),
        first=graphene.Int(default_value=5),
    )

    def resolve_global_search(self, info, term, types=None, first=5):
        user = info.context.user
        if not user or not user.is_authenticated:
            return []

        q_term = (term or "").strip()[:100]
        if not q_term:
            return []

        limit = max(1, min(int(first or 5), 20))
        allowed_types = set(types) if types else {
            "Individual",
            "Group",
            "Ticket",
            "BenefitPlan",
            "Payroll",
            "User",
        }
        results = []

        if "Individual" in allowed_types:
            try:
                from individual.models import Individual
                from individual.apps import IndividualConfig
                if user.has_perms(IndividualConfig.gql_individual_search_perms):
                    qs = Individual.objects.filter(
                        Q(is_deleted=False)
                        & (
                            Q(first_name__icontains=q_term)
                            | Q(last_name__icontains=q_term)
                            | Q(nib__icontains=q_term)
                        )
                    )[:limit]
                    for obj in qs:
                        results.append(
                            GlobalSearchResultGQLType(
                                type="Individual",
                                id=str(obj.id),
                                uuid=str(obj.id),
                                label=f"{obj.first_name or ''} {obj.last_name or ''}".strip() or str(obj.id),
                                sublabel=obj.nib or "",
                            )
                        )
            except Exception:
                pass

        if "Group" in allowed_types:
            try:
                from individual.models import Group
                from individual.apps import IndividualConfig
                if user.has_perms(IndividualConfig.gql_group_search_perms):
                    qs = Group.objects.filter(Q(is_deleted=False) & Q(code__icontains=q_term))[:limit]
                    for obj in qs:
                        results.append(
                            GlobalSearchResultGQLType(
                                type="Group",
                                id=str(obj.id),
                                uuid=str(obj.id),
                                label=obj.code or str(obj.id),
                                sublabel="Agregado",
                            )
                        )
            except Exception:
                pass

        if "Ticket" in allowed_types:
            try:
                from grievance_social_protection.models import Ticket
                from grievance_social_protection.apps import TicketConfig
                if user.has_perms(TicketConfig.gql_query_tickets_perms):
                    qs = Ticket.objects.filter(
                        Q(code__icontains=q_term) | Q(title__icontains=q_term)
                    )[:limit]
                    for obj in qs:
                        results.append(
                            GlobalSearchResultGQLType(
                                type="Ticket",
                                id=str(obj.uuid),
                                uuid=str(obj.uuid),
                                label=obj.title or obj.code or str(obj.uuid),
                                sublabel=obj.code or "",
                            )
                        )
            except Exception:
                pass

        if "Payroll" in allowed_types:
            try:
                from payroll.models import Payroll
                from payroll.apps import PayrollConfig
                if user.has_perms(PayrollConfig.gql_payroll_search_perms):
                    qs = Payroll.objects.filter(Q(is_deleted=False) & Q(name__icontains=q_term))[:limit]
                    for obj in qs:
                        results.append(
                            GlobalSearchResultGQLType(
                                type="Payroll",
                                id=str(obj.id),
                                uuid=str(obj.id),
                                label=obj.name or str(obj.id),
                                sublabel=obj.status or "",
                            )
                        )
            except Exception:
                pass

        if "User" in allowed_types:
            try:
                from core.models import User
                if user.is_superuser or user.has_perm("core.view_user"):
                    qs = User.objects.filter(
                        Q(username__icontains=q_term)
                        | Q(first_name__icontains=q_term)
                        | Q(last_name__icontains=q_term)
                    )[:limit]
                    for obj in qs:
                        results.append(
                            GlobalSearchResultGQLType(
                                type="User",
                                id=str(obj.id),
                                uuid=str(obj.id),
                                label=obj.username,
                                sublabel=f"{obj.first_name or ''} {obj.last_name or ''}".strip(),
                            )
                        )
            except Exception:
                pass

        return results
