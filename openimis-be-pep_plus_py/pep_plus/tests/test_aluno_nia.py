"""Alunos: NIA do agregado familiar nas queries (campo nia e filtro)."""
from graphene import Schema
from graphene.test import Client

from core.models import Role
from core.models.openimis_graphql_test_case import openIMISGraphQLTestCase, BaseTestContext
from core.test_helpers import create_test_interactive_user

from pep_plus.models import Aluno
from pep_plus.schema import Query, Mutation


class AlunoNiaTestCase(openIMISGraphQLTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        from individual.models import Group, GroupIndividual, Individual

        admin_role = Role.objects.filter(is_system=64, validity_to__isnull=True).first()
        cls.admin = create_test_interactive_user(username='nia_admin', roles=[admin_role.id])
        cls.gql = Client(Schema(query=Query, mutation=Mutation))

        # Membro activo de um agregado: o NIA vem do código do agregado
        group = Group(code='TN1AA1', json_ext={})
        group.save(username=cls.admin.username)
        member = Individual(first_name='Rui', last_name='Neves', dob='2015-01-01',
                            json_ext={'agregado_id': 'TN1AA1'})
        member.save(username=cls.admin.username)
        GroupIndividual(group=group, individual=member, role='SON').save(username=cls.admin.username)
        Aluno.objects.create(individual=member, id_da_crianca='NIA-TESTE-1')

        # Sem ligação a um agregado: o NIA guardado na pessoa pela importação
        loose = Individual(first_name='Eva', last_name='Neves', dob='2016-01-01', json_ext={'agregado_id': 'tn2bb2'})
        loose.save(username=cls.admin.username)
        Aluno.objects.create(individual=loose, id_da_crianca='NIA-TESTE-2')

        # Sem NIA
        other = Individual(first_name='Ana', last_name='Lopes', dob='2016-01-01', json_ext={})
        other.save(username=cls.admin.username)
        Aluno.objects.create(individual=other, id_da_crianca='NIA-TESTE-3')

    def alunos(self, nia=None):
        result = self.gql.execute(
            'query($nia: String) { alunos(nia: $nia, idDaCrianca_Icontains: "NIA-TESTE") '
            '{ edges { node { idDaCrianca nia } } } }',
            variables={'nia': nia}, context=BaseTestContext(self.admin).get_request())
        self.assertNotIn('errors', result, result)
        return sorted((e['node']['idDaCrianca'], e['node']['nia']) for e in result['data']['alunos']['edges'])

    def test_campo_nia(self):
        self.assertEqual(self.alunos(), [('NIA-TESTE-1', 'TN1AA1'), ('NIA-TESTE-2', 'TN2BB2'),
                                         ('NIA-TESTE-3', None)])

    def test_filtro_nia(self):
        self.assertEqual(self.alunos('tn1aa1'), [('NIA-TESTE-1', 'TN1AA1')])
        self.assertEqual(self.alunos(' TN2BB2 '), [('NIA-TESTE-2', 'TN2BB2')])
        self.assertEqual(self.alunos('XX0XX0'), [])
