from django.db import migrations


ME_ROLE_NAMES = [
    'Supervisora Geral — Módulo Educacional',
    'Administrador — Módulo Educacional',
    'Operador de Dados — Módulo Educacional',
    'Registador de Faltas — Módulo Educacional',
]


def separate_me_perms(apps, schema_editor):
    from django.utils import timezone
    from core.models import Role, RoleRight

    now = timezone.now()
    for role in Role.objects.filter(name__in=ME_ROLE_NAMES, validity_to__isnull=True):
        # Garantir 159060 (gql_query_modulo_educacional_perms)
        if not RoleRight.objects.filter(role=role, right_id=159060, validity_to__isnull=True).exists():
            RoleRight.objects.create(role=role, right_id=159060, audit_user_id=1, validity_from=now)
        # Remover 159001 (gql_query_pep_perms / individual search)
        RoleRight.objects.filter(role=role, right_id=159001, validity_to__isnull=True).update(validity_to=now)


def revert_me_perms(apps, schema_editor):
    from django.utils import timezone
    from core.models import Role, RoleRight

    now = timezone.now()
    for role in Role.objects.filter(name__in=ME_ROLE_NAMES, validity_to__isnull=True):
        if not RoleRight.objects.filter(role=role, right_id=159001, validity_to__isnull=True).exists():
            RoleRight.objects.create(role=role, right_id=159001, audit_user_id=1, validity_from=now)
        RoleRight.objects.filter(role=role, right_id=159060, validity_to__isnull=True).update(validity_to=now)


class Migration(migrations.Migration):

    dependencies = [
        ('pep_plus', '0029_faltas_por_disciplina_trimestre'),
    ]

    operations = [
        migrations.RunPython(separate_me_perms, revert_me_perms),
    ]
