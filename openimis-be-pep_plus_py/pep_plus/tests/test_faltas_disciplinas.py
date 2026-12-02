"""Assiduidade escolar: limite de faltas por classe, faltas por disciplina/trimestre, perfil de faltas e pesquisa."""
import json

from graphene import Schema
from graphene.test import Client

from core.models import MutationLog, Role
from core.models.openimis_graphql_test_case import openIMISGraphQLTestCase, BaseTestContext
from core.test_helpers import create_test_interactive_user

from pep_plus.models import Aluno, Classe, ClasseDisciplina, Disciplina, ModuloEducacional, ModuloEducacionalDisciplina
from pep_plus.schema import Query, Mutation

FALTAS_ROLE = 'Registador de Faltas — Módulo Educacional'


def error_text(log):
    return json.dumps(json.loads(log.error), ensure_ascii=False) if log.error else ''


class FaltasDisciplinasTestCase(openIMISGraphQLTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        admin_role = Role.objects.filter(is_system=64, validity_to__isnull=True).first()
        cls.admin = create_test_interactive_user(username='faltas_admin', roles=[admin_role.id])
        faltas_role = Role.objects.get(name=FALTAS_ROLE, validity_to__isnull=True)
        cls.registador = create_test_interactive_user(username='faltas_registador', roles=[faltas_role.id])

        cls.mat = Disciplina.objects.create(nome='Matemática T', nivel='BASICA', quantidade_faltas_aceitaveis=10)
        cls.port = Disciplina.objects.create(nome='Português T', nivel='BASICA', quantidade_faltas_aceitaveis=8)
        cls.ciencias = Disciplina.objects.create(nome='Ciências T', nivel='BASICA')
        cls.fisica = Disciplina.objects.create(nome='Física T', nivel='AVANCADA')
        cls.gql = Client(Schema(query=Query, mutation=Mutation))

    # --- helpers -------------------------------------------------------------

    def mutate(self, user, mutation, input_vars, mutation_id):
        input_type = mutation[0].upper() + mutation[1:] + 'MutationInput'
        result = self.gql.execute(
            f'mutation($input: {input_type}!) {{ {mutation}(input: $input) {{ clientMutationId }} }}',
            variables={'input': {**input_vars, 'clientMutationId': mutation_id}},
            context=BaseTestContext(user).get_request())
        self.assertNotIn('errors', result, result)
        return MutationLog.objects.get(client_mutation_id=mutation_id)

    def criar_classe(self, codigo, disciplinas):
        log = self.mutate(self.admin, 'createClasse', {'nome': f'Classe {codigo}', 'codigo': codigo,
                                                       'disciplinas': disciplinas}, f'classe-{codigo}')
        self.assertFalse(log.error, log.error)
        return Classe.objects.get(codigo=codigo, validity_to__isnull=True)

    def falta(self, disciplina, numero, trimestre):
        return {'disciplinaId': str(disciplina.id), 'numeroDeFaltas': numero, 'trimestre': trimestre}

    # --- classe: limite de faltas por disciplina -------------------------------

    def test_classe_limite_proprio_sem_alterar_disciplina(self):
        classe = self.criar_classe('T1', [
            {'disciplinaId': str(self.mat.id), 'quantidadeFaltasAceitaveis': 5},
            {'disciplinaId': str(self.port.id)},
        ])
        mat = ClasseDisciplina.objects.get(classe=classe, disciplina=self.mat)
        port = ClasseDisciplina.objects.get(classe=classe, disciplina=self.port)
        self.assertEqual(mat.limite_faltas, 5)
        self.assertEqual(port.limite_faltas, 8)  # sem limite próprio: vale o da disciplina
        self.mat.refresh_from_db()
        self.assertEqual(self.mat.quantidade_faltas_aceitaveis, 10)

        result = self.gql.execute(
            '{ classes(codigo: "T1") { edges { node { disciplinasAssociadas { edges { node { '
            'quantidadeFaltasAceitaveis limiteFaltas disciplina { nome } } } } } } } }',
            context=BaseTestContext(self.admin).get_request())
        self.assertNotIn('errors', result, result)
        nodes = result['data']['classes']['edges'][0]['node']['disciplinasAssociadas']['edges']
        limites = {n['node']['disciplina']['nome']: (n['node']['quantidadeFaltasAceitaveis'], n['node']['limiteFaltas'])
                   for n in nodes}
        self.assertEqual(limites, {'Matemática T': (5, 5), 'Português T': (None, 8)})

    def test_classe_update_e_duplicado(self):
        classe = self.criar_classe('T2', [{'disciplinaId': str(self.mat.id), 'quantidadeFaltasAceitaveis': 5}])
        log = self.mutate(self.admin, 'updateClasse', {'id': str(classe.id), 'disciplinas': [
            {'disciplinaId': str(self.mat.id), 'quantidadeFaltasAceitaveis': 3}]}, 'classe-T2-upd')
        self.assertFalse(log.error, log.error)
        self.assertEqual(ClasseDisciplina.objects.get(classe=classe).quantidade_faltas_aceitaveis, 3)

        log = self.mutate(self.admin, 'updateClasse', {'id': str(classe.id), 'disciplinas': [
            {'disciplinaId': str(self.mat.id)}, {'disciplinaId': str(self.mat.id)}]}, 'classe-T2-dup')
        self.assertIn('repetida', error_text(log))
        self.assertEqual(ClasseDisciplina.objects.get(classe=classe).quantidade_faltas_aceitaveis, 3)

    # --- registo: faltas por disciplina e trimestre ----------------------------

    def test_modulo_faltas_por_trimestre(self):
        classe = self.criar_classe('T3', [{'disciplinaId': str(self.mat.id)}, {'disciplinaId': str(self.port.id)}])
        log = self.mutate(self.admin, 'createModuloEducacional', {
            'nome': 'ALUNO T3', 'classeId': str(classe.id),
            'disciplinasBasicas': [self.falta(self.mat, 2, 1), self.falta(self.mat, 0, 2), self.falta(self.port, 1, 1)],
        }, 'modulo-T3')
        self.assertFalse(log.error, log.error)
        modulo = ModuloEducacional.objects.get(nome='ALUNO T3')
        rows = set(ModuloEducacionalDisciplina.objects.filter(modulo=modulo)
                   .values_list('disciplina_id', 'trimestre', 'numero_de_faltas', 'tipo'))
        self.assertEqual(rows, {(self.mat.id, 1, 2, 'BASICA'), (self.mat.id, 2, 0, 'BASICA'),
                                (self.port.id, 1, 1, 'BASICA')})

        # update: substitui só as disciplinas básicas
        log = self.mutate(self.admin, 'updateModuloEducacional', {
            'id': str(modulo.id), 'nome': 'ALUNO T3', 'disciplinasBasicas': [self.falta(self.mat, 4, 3)]},
            'modulo-T3-upd')
        self.assertFalse(log.error, log.error)
        rows = list(ModuloEducacionalDisciplina.objects.filter(modulo=modulo)
                    .values_list('disciplina_id', 'trimestre', 'numero_de_faltas'))
        self.assertEqual(rows, [(self.mat.id, 3, 4)])

    def test_modulo_validacoes(self):
        classe = self.criar_classe('T4', [{'disciplinaId': str(self.mat.id)}, {'disciplinaId': str(self.fisica.id)}])
        casos = {
            'trimestre': ([self.falta(self.mat, 1, 4)], [], 'trimestre inválido'),
            'sem-trimestre': ([self.falta(self.mat, 1, None)], [], 'trimestre inválido'),
            'duplicado': ([self.falta(self.mat, 1, 1), self.falta(self.mat, 2, 1)], [], 'repetida'),
            'negativo': ([self.falta(self.mat, -1, 1)], [], 'negativo'),
            'tipo': ([self.falta(self.fisica, 1, 1)], [], 'disciplinas avançadas'),
            'classe': ([self.falta(self.ciencias, 1, 1)], [], 'não pertence à classe'),
        }
        for nome, (basicas, avancadas, mensagem) in casos.items():
            with self.subTest(nome):
                log = self.mutate(self.admin, 'createModuloEducacional', {
                    'nome': f'ALUNO T4 {nome}', 'classeId': str(classe.id),
                    'disciplinasBasicas': basicas, 'disciplinasAvancadas': avancadas}, f'modulo-T4-{nome}')
                self.assertIn(mensagem, error_text(log))
                self.assertFalse(ModuloEducacional.objects.filter(nome=f'ALUNO T4 {nome}').exists())

    def test_campos_retirados_do_input(self):
        result = self.gql.execute(
            'mutation { createModuloEducacional(input: { nome: "X", faixaDeFaltas: LOW }) { clientMutationId } }',
            context=BaseTestContext(self.admin).get_request())
        self.assertIn('errors', result)
        result = self.gql.execute('{ alunos { edges { node { escolaActual { id } } } } }',
                                  context=BaseTestContext(self.admin).get_request())
        self.assertIn('errors', result)

    # --- perfil de faltas ------------------------------------------------------

    def test_perfil_faltas_regista_mas_nao_gere_alunos(self):
        log = self.mutate(self.registador, 'createModuloEducacional', {
            'nome': 'ALUNO PERFIL', 'disciplinasBasicas': [self.falta(self.mat, 1, 1)]}, 'perfil-modulo')
        self.assertFalse(log.error, log.error)
        log = self.mutate(self.registador, 'createAluno', {'firstName': 'Ana', 'lastName': 'Perfil'}, 'perfil-aluno')
        self.assertIn('unauthorized', error_text(log))

    # --- pesquisa por nome -----------------------------------------------------

    def test_pesquisa_varias_palavras_maiusculas_acentos(self):
        from individual.models import Individual
        person = Individual(first_name='Paulo Jorge', last_name='da Conceição', dob='2015-01-01')
        person.save(username=self.admin.username)
        Aluno.objects.create(individual=person, id_da_crianca='CRI-TESTE-1')
        ModuloEducacional.objects.create(nome='ANA CONCEIÇÃO DOS SANTOS')

        def alunos(search):
            result = self.gql.execute('query($s: String) { alunos(search: $s) { edges { node { idDaCrianca } } } }',
                                      variables={'s': search}, context=BaseTestContext(self.admin).get_request())
            self.assertNotIn('errors', result, result)
            return [e['node']['idDaCrianca'] for e in result['data']['alunos']['edges']]

        for search in ('Paulo Jorge', 'paulo   jorge', 'PAULO conceicao', 'jorge da concei'):
            with self.subTest(search):
                self.assertEqual(alunos(search), ['CRI-TESTE-1'])
        self.assertEqual(alunos('Paulo Pedro'), [])

        result = self.gql.execute('{ modulosEducacionais(search: "ana conceicao santos") { edges { node { nome } } } }',
                                  context=BaseTestContext(self.admin).get_request())
        self.assertNotIn('errors', result, result)
        self.assertEqual([e['node']['nome'] for e in result['data']['modulosEducacionais']['edges']],
                         ['ANA CONCEIÇÃO DOS SANTOS'])
