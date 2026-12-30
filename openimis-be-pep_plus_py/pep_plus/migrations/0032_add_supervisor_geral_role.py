from django.db import migrations


ROLE_NAME = 'Supervisor Geral'

# Permissões exclusivamente de leitura em todo o KÉ NON (sem criar, editar, eliminar, aprovar ou pagar)
READ_ONLY_RIGHTS = [
    # core
    121701,  # gql_query_users_perms
    122001,  # gql_query_roles_perms
    # location
    121901,  # gql_query_locations_perms
    # individual
    159001,  # gql_individual_search_perms
    159005,  # gql_query_individual_photo_perms
    180001,  # gql_group_search_perms
    # social_protection
    160001,  # gql_benefit_plan_search_perms
    170001,  # gql_beneficiary_search_perms
    171001,  # gql_schema_search_perms
    # pep_plus
    159000,  # gql_query_pep_perms
    159060,  # gql_query_modulo_educacional_perms
    # grievance_social_protection
    127000,  # gql_query_tickets_perms
    127004,  # gql_query_comments_perms
    # contribution_plan (planos de pagamento)
    157101,  # gql_query_paymentplan_perms
    # payment_cycle
    200001,  # gql_query_payment_cycle_perms
    # payroll
    201001,  # gql_payment_point_search_perms
    202001,  # gql_payroll_search_perms
    206001,  # gql_csv_reconciliation_search_perms
    # invoice (faturas e transferências)
    155101,  # gql_invoice_search_perms
    155201,  # gql_invoice_payment_search_perms
    155301,  # gql_invoice_event_search_perms
    156101,  # gql_bill_search_perms
    156201,  # gql_bill_payment_search_perms
    156301,  # gql_bill_event_search_perms
    # report & opensearch_reports
    131200,  # gql_query_report_perms
    199001,  # gql_opensearch_dashboard_search_perms
    # tasks_management
    190001,  # gql_task_group_search_perms
    191001,  # gql_task_search_perms
    191005,  # gql_task_search_all_perms
]


def create_supervisor_geral(apps, schema_editor):
    from django.utils import timezone
    from core.models import Role, RoleRight

    now = timezone.now()
    role = Role.objects.filter(name=ROLE_NAME, validity_to__isnull=True).first()
    if not role:
        role = Role.objects.create(
            name=ROLE_NAME,
            alt_language='General Supervisor (Read-Only)',
            is_system=0,
            is_blocked=False,
            audit_user_id=1,
            validity_from=now,
        )

    existing = set(
        RoleRight.objects.filter(role=role, validity_to__isnull=True).values_list('right_id', flat=True)
    )
    for right_id in READ_ONLY_RIGHTS:
        if right_id not in existing:
            RoleRight.objects.create(
                role=role,
                right_id=right_id,
                audit_user_id=1,
                validity_from=now,
            )


def remove_supervisor_geral(apps, schema_editor):
    from django.utils import timezone
    from core.models import Role, RoleRight

    now = timezone.now()
    for role in Role.objects.filter(name=ROLE_NAME, validity_to__isnull=True):
        RoleRight.objects.filter(role=role, validity_to__isnull=True).update(validity_to=now)
        role.validity_to = now
        role.save(update_fields=['validity_to'])


class Migration(migrations.Migration):

    dependencies = [
        ('pep_plus', '0031_separate_pep_query_perm'),
    ]

    operations = [
        migrations.RunPython(create_supervisor_geral, remove_supervisor_geral),
    ]
