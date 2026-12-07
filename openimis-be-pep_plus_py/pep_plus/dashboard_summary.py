import graphene
from django.apps import apps
from django.db.models import Count
from django.db.models.functions import TruncMonth


class MonthlyPaymentPointType(graphene.ObjectType):
    month = graphene.String()
    count = graphene.Int()
    amount = graphene.Float()


class DashboardSummaryType(graphene.ObjectType):
    individuals_count = graphene.Int()
    households_count = graphene.Int()
    open_tickets_count = graphene.Int()
    pending_payrolls_count = graphene.Int()
    monthly_payments = graphene.List(MonthlyPaymentPointType)


def _safe_count(app_label, model_name, **filters):
    try:
        model = apps.get_model(app_label, model_name)
        qs = model.objects.all()
        if hasattr(model, "is_deleted"):
            qs = qs.filter(is_deleted=False)
        if filters:
            qs = qs.filter(**filters)
        return qs.count()
    except Exception:
        return 0


class DashboardSummaryMixin(graphene.ObjectType):
    dashboard_summary = graphene.Field(DashboardSummaryType)

    def resolve_dashboard_summary(self, info, **kwargs):
        individuals_count = _safe_count("individual", "Individual")
        households_count = _safe_count("individual", "Group")
        open_tickets_count = 0
        try:
            Ticket = apps.get_model("grievance_social_protection", "Ticket")
            qs = Ticket.objects.filter(is_deleted=False) if hasattr(Ticket, "is_deleted") else Ticket.objects.all()
            if hasattr(Ticket, "ticket_status"):
                qs = qs.exclude(ticket_status__in=["CLOSED", "RESOLVED"])
            open_tickets_count = qs.count()
        except Exception:
            open_tickets_count = 0

        pending_payrolls_count = 0
        monthly_payments = []
        try:
            Payroll = apps.get_model("payroll", "Payroll")
            qs = Payroll.objects.filter(is_deleted=False) if hasattr(Payroll, "is_deleted") else Payroll.objects.all()
            if hasattr(Payroll, "status"):
                pending_payrolls_count = qs.exclude(status__in=["PAID", "RECONCILED", "CLOSED"]).count()
            else:
                pending_payrolls_count = qs.count()

            date_field = "date_valid_from" if hasattr(Payroll, "date_valid_from") else "created_at"
            if hasattr(Payroll, date_field):
                rows = (
                    qs.exclude(**{f"{date_field}__isnull": True})
                    .annotate(m=TruncMonth(date_field))
                    .values("m")
                    .annotate(c=Count("id"))
                    .order_by("-m")[:6]
                )
                for r in reversed(list(rows)):
                    monthly_payments.append(
                        MonthlyPaymentPointType(
                            month=r["m"].strftime("%Y-%m") if r["m"] else "",
                            count=r["c"] or 0,
                            amount=float(r["c"] or 0),
                        )
                    )
        except Exception:
            pass

        return DashboardSummaryType(
            individuals_count=individuals_count,
            households_count=households_count,
            open_tickets_count=open_tickets_count,
            pending_payrolls_count=pending_payrolls_count,
            monthly_payments=monthly_payments,
        )
