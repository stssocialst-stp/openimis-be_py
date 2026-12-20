from django.db import migrations


# Direitos exclusivos de gestão/operação PEP+ (exclui 159001 de Indivíduos e 15906x de Educação)
PEP_ACTION_RIGHTS = [
    159011, 159012, 159013, 159014,
    159021, 159022, 159023,
    159031, 159032,
    159041,
    159051,
    159071, 159072,
    159081, 159082,
    159091, 159092,
    159101, 159102,
    159111,
    159121, 159122,
]


def add_pep_query_perm(apps, schema_editor):
    from django.utils import timezone
    from core.models import Role, RoleRight

    now = timezone.now()
    pep_role_ids = set(
        RoleRight.objects.filter(
            right_id__in=PEP_ACTION_RIGHTS,
            validity_to__isnull=True,
        ).values_list('role_id', flat=True)
    )
    for role in Role.objects.filter(id__in=pep_role_ids, validity_to__isnull=True):
        if not RoleRight.objects.filter(role=role, right_id=159000, validity_to__isnull=True).exists():
            RoleRight.objects.create(role=role, right_id=159000, audit_user_id=1, validity_from=now)


def revert_pep_query_perm(apps, schema_editor):
    from django.utils import timezone
    from core.models import RoleRight

    now = timezone.now()
    RoleRight.objects.filter(right_id=159000, validity_to__isnull=True).update(validity_to=now)


class Migration(migrations.Migration):

    dependencies = [
        ('pep_plus', '0030_separate_modulo_educacional_perms'),
    ]

    operations = [
        migrations.RunPython(add_pep_query_perm, revert_pep_query_perm),
    ]
