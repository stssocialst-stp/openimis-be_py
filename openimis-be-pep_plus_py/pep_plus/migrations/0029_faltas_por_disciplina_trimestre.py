# Assiduidade escolar:
# - limite de faltas por disciplina só para uma classe (ClasseDisciplina);
# - faltas por disciplina e trimestre no registo (ModuloEducacionalDisciplina);
# - extensão unaccent para a pesquisa por nome sem acentos (se a BD o permitir);
# - direito 159063 e perfil "Registador de Faltas — Módulo Educacional".
#
# Nota: o makemigrations mostra outras diferenças antigas de estado (audit_user_id, etc.)
# que não pertencem a esta alteração e foram deixadas de fora de propósito.
import logging

from django.db import migrations, models, transaction

logger = logging.getLogger(__name__)

FALTAS_RIGHT = 159063
FALTAS_ROLE = {
    'name': 'Registador de Faltas — Módulo Educacional',
    'rights': [159001, FALTAS_RIGHT],  # ver + registar/editar faltas; não gere alunos nem apaga
}


def create_unaccent(apps, schema_editor):
    connection = schema_editor.connection
    if connection.vendor != 'postgresql':
        return
    try:
        with transaction.atomic(using=connection.alias):
            with connection.cursor() as cursor:
                cursor.execute('CREATE EXTENSION IF NOT EXISTS unaccent')
    except Exception as exc:
        # Sem permissão: a pesquisa continua a funcionar, só não ignora acentos.
        logger.warning('[PEP+] Não foi possível criar a extensão unaccent: %s', exc)


def seed_faltas_role(apps, schema_editor):
    from django.utils import timezone
    from core.models import Role, RoleRight

    now = timezone.now()
    role, _ = Role.objects.get_or_create(
        name=FALTAS_ROLE['name'],
        validity_to__isnull=True,
        defaults={'is_system': 0, 'is_blocked': False, 'audit_user_id': -1, 'validity_from': now},
    )
    for right_id in FALTAS_ROLE['rights']:
        RoleRight.objects.get_or_create(
            role=role, right_id=right_id, validity_to__isnull=True,
            defaults={'audit_user_id': -1, 'validity_from': now},
        )


def unseed_faltas_role(apps, schema_editor):
    from django.utils import timezone
    from core.models import Role, RoleRight

    now = timezone.now()
    for role in Role.objects.filter(name=FALTAS_ROLE['name'], validity_to__isnull=True):
        RoleRight.objects.filter(role=role, validity_to__isnull=True).update(validity_to=now)
        role.validity_to = now
        role.save()


class Migration(migrations.Migration):

    dependencies = [
        ('pep_plus', '0028_add_ano_lectivo_aluno'),
    ]

    operations = [
        migrations.AddField(
            model_name='classedisciplina',
            name='quantidade_faltas_aceitaveis',
            field=models.IntegerField(blank=True, db_column='QuantidadeFaltasAceitaveis',
                                      help_text='Número máximo de faltas nesta disciplina, só para esta classe',
                                      null=True),
        ),
        migrations.AddField(
            model_name='moduloeducacionaldisciplina',
            name='trimestre',
            field=models.SmallIntegerField(blank=True, db_column='Trimestre', null=True),
        ),
        migrations.AddField(
            model_name='moduloeducacionaldisciplina',
            name='numero_de_faltas',
            field=models.IntegerField(blank=True, db_column='NumeroDeFaltas', null=True),
        ),
        migrations.AlterUniqueTogether(
            name='moduloeducacionaldisciplina',
            unique_together={('modulo', 'disciplina', 'trimestre')},
        ),
        migrations.RunPython(create_unaccent, migrations.RunPython.noop),
        migrations.RunPython(seed_faltas_role, unseed_faltas_role),
    ]
