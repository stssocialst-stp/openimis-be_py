import graphene
from django.db.models import Q


class UpstreamSearchResultGQLType(graphene.ObjectType):
    id = graphene.String(required=True)
    code = graphene.String()
    label = graphene.String(required=True)
    extra = graphene.String()


class UpstreamSearchMixin(graphene.ObjectType):
    search_users = graphene.List(UpstreamSearchResultGQLType, search=graphene.String(required=True), first=graphene.Int(default_value=20))
    search_benefit_plans = graphene.List(UpstreamSearchResultGQLType, search=graphene.String(required=True), first=graphene.Int(default_value=20))
    search_health_facilities = graphene.List(UpstreamSearchResultGQLType, search=graphene.String(required=True), first=graphene.Int(default_value=20))
    search_medical_items = graphene.List(UpstreamSearchResultGQLType, search=graphene.String(required=True), first=graphene.Int(default_value=20))
    search_medical_services = graphene.List(UpstreamSearchResultGQLType, search=graphene.String(required=True), first=graphene.Int(default_value=20))
    search_contracts = graphene.List(UpstreamSearchResultGQLType, search=graphene.String(required=True), first=graphene.Int(default_value=20))
    search_policy_holders = graphene.List(UpstreamSearchResultGQLType, search=graphene.String(required=True), first=graphene.Int(default_value=20))

    def _clean_term(self, search, first):
        term = (search or "").strip()[:100]
        limit = max(1, min(int(first or 20), 50))
        return term, limit

    def resolve_search_users(self, info, search, first=20):
        user = info.context.user
        if not user or not user.is_authenticated:
            return []
        term, limit = self._clean_term(search, first)
        if not term:
            return []
        from core.models import User
        qs = User.objects.filter(
            Q(username__icontains=term) | Q(first_name__icontains=term) | Q(last_name__icontains=term) | Q(email__icontains=term)
        )[:limit]
        return [UpstreamSearchResultGQLType(id=str(o.id), code=o.username, label=f"{o.first_name or ''} {o.last_name or ''}".strip() or o.username, extra=o.email or "") for o in qs]

    def resolve_search_benefit_plans(self, info, search, first=20):
        user = info.context.user
        if not user or not user.is_authenticated:
            return []
        term, limit = self._clean_term(search, first)
        if not term:
            return []
        from social_protection.models import BenefitPlan
        qs = BenefitPlan.objects.filter(Q(is_deleted=False) & (Q(code__icontains=term) | Q(name__icontains=term)))[:limit]
        return [UpstreamSearchResultGQLType(id=str(o.id), code=o.code, label=o.name or o.code, extra="") for o in qs]

    def resolve_search_health_facilities(self, info, search, first=20):
        user = info.context.user
        if not user or not user.is_authenticated:
            return []
        term, limit = self._clean_term(search, first)
        if not term:
            return []
        from location.models import HealthFacility
        qs = HealthFacility.objects.filter(Q(validity_to__isnull=True) & (Q(code__icontains=term) | Q(name__icontains=term)))[:limit]
        return [UpstreamSearchResultGQLType(id=str(o.id), code=o.code, label=o.name or o.code, extra="") for o in qs]

    def resolve_search_medical_items(self, info, search, first=20):
        user = info.context.user
        if not user or not user.is_authenticated:
            return []
        term, limit = self._clean_term(search, first)
        if not term:
            return []
        from medical.models import Item
        qs = Item.objects.filter(Q(validity_to__isnull=True) & (Q(code__icontains=term) | Q(name__icontains=term)))[:limit]
        return [UpstreamSearchResultGQLType(id=str(o.id), code=o.code, label=o.name or o.code, extra="") for o in qs]

    def resolve_search_medical_services(self, info, search, first=20):
        user = info.context.user
        if not user or not user.is_authenticated:
            return []
        term, limit = self._clean_term(search, first)
        if not term:
            return []
        from medical.models import Service
        qs = Service.objects.filter(Q(validity_to__isnull=True) & (Q(code__icontains=term) | Q(name__icontains=term)))[:limit]
        return [UpstreamSearchResultGQLType(id=str(o.id), code=o.code, label=o.name or o.code, extra="") for o in qs]

    def resolve_search_contracts(self, info, search, first=20):
        user = info.context.user
        if not user or not user.is_authenticated:
            return []
        term, limit = self._clean_term(search, first)
        if not term:
            return []
        from contract.models import Contract
        qs = Contract.objects.filter(Q(is_deleted=False) & Q(code__icontains=term))[:limit]
        return [UpstreamSearchResultGQLType(id=str(o.id), code=o.code, label=o.code, extra="") for o in qs]

    def resolve_search_policy_holders(self, info, search, first=20):
        user = info.context.user
        if not user or not user.is_authenticated:
            return []
        term, limit = self._clean_term(search, first)
        if not term:
            return []
        from policyholder.models import PolicyHolder
        qs = PolicyHolder.objects.filter(Q(is_deleted=False) & (Q(code__icontains=term) | Q(trade_name__icontains=term)))[:limit]
        return [UpstreamSearchResultGQLType(id=str(o.id), code=o.code, label=o.trade_name or o.code, extra="") for o in qs]
