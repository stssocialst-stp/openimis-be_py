import datetime
import uuid
import core.fields
from django.db import migrations, models
from django.db.models import Q
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('individual', '0001_initial'),
        ('pep_plus', '0032_add_supervisor_geral_role'),
    ]

    operations = [
        migrations.CreateModel(
            name='GrupoFamiliarMembro',
            fields=[
                ('validity_from', core.fields.DateTimeField(db_column='ValidityFrom', default=core.fields.datetime.datetime.now)),
                ('validity_to', core.fields.DateTimeField(blank=True, db_column='ValidityTo', null=True)),
                ('legacy_id', models.IntegerField(blank=True, db_column='LegacyID', null=True)),
                ('id', models.AutoField(db_column='GrupoFamiliarMembroID', primary_key=True, serialize=False)),
                ('uuid', models.CharField(db_column='GrupoFamiliarMembroUUID', default=uuid.uuid4, max_length=36, unique=True)),
                ('data_entrada', models.DateField(db_column='DataEntrada', default=datetime.date.today)),
                ('data_saida', models.DateField(blank=True, db_column='DataSaida', null=True)),
                ('observacoes', models.TextField(blank=True, db_column='Observacoes', null=True)),
                ('agregado', models.ForeignKey(db_column='AgregadoID', on_delete=django.db.models.deletion.PROTECT, related_name='grupos_pep', to='individual.group')),
                ('grupo_familiar', models.ForeignKey(db_column='GrupoFamiliarID', on_delete=django.db.models.deletion.CASCADE, related_name='membros', to='pep_plus.grupofamiliar')),
            ],
            options={
                'db_table': 'tblGrupoFamiliarMembro',
                'managed': True,
            },
        ),
        migrations.AddConstraint(
            model_name='grupofamiliarmembro',
            constraint=models.UniqueConstraint(
                condition=Q(('data_saida__isnull', True), ('validity_to__isnull', True)),
                fields=('agregado',),
                name='uq_agregado_um_grupo_ativo',
            ),
        ),
    ]
