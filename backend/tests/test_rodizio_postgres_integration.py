"""Regressões HU-020 em PostgreSQL migrado; nunca usa create_all ou banco de desenvolvimento.

Defina HU020_INTEGRATION_DATABASE_URL apontando exclusivamente para hu020_integration
e aplique alembic upgrade head nesse banco antes de executar este módulo.
"""
import os
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import date, time, timedelta
from urllib.parse import urlparse
from uuid import uuid4

URL = os.getenv("HU020_INTEGRATION_DATABASE_URL")
if URL and not (
    urlparse(URL).scheme.startswith("postgresql")
    and urlparse(URL).path.lstrip("/") == "hu020_integration"
):
    raise RuntimeError("HU020_INTEGRATION_DATABASE_URL deve apontar para hu020_integration.")

if URL:
    from sqlalchemy import create_engine, text
    from sqlalchemy.exc import IntegrityError
    from sqlalchemy.orm import Session
    import main  # registra os modelos reais; schema vem exclusivamente das migrations
    from src.modulos.alocacao_diaria.application.dtos.rodizio_dto import RodizioRequestDTO
    from src.modulos.alocacao_diaria.application.services.alocacao_service import AlocacaoService
    from src.modulos.alocacao_diaria.application.services.rodizio_service import RodizioError, RodizioService
    from src.modulos.alocacao_diaria.model.entities.rodizio_frota import RodizioFrotaORM
    from src.modulos.agendamentos.model.entities.agendamento import AgendamentoORM
    from src.modulos.crud_basicos.domain.entities.faculdade import FaculdadeORM
    from src.modulos.crud_basicos.domain.entities.onibus import OnibusORM
    from src.modulos.rotas.model.entities.rota_principal import RotaPrincipalORM
    from src.modulos.usuarios.model.entities.usuario import UsuarioORM
    from src.modulos.usuarios.model.entities.aluno import AlunoORM
    from src.modulos.arquivos.model.entities.arquivo import ArquivoORM


@unittest.skipUnless(URL, "defina HU020_INTEGRATION_DATABASE_URL para o PostgreSQL isolado")
class RodizioPostgresTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = create_engine(URL)
        with cls.engine.connect() as conn:
            if conn.execute(text("SELECT version_num FROM alembic_version")).scalar() != "89_rodizio_ativo_unico":
                raise RuntimeError("Aplique as migrations da HU-020 no banco isolado antes dos testes.")

    @classmethod
    def tearDownClass(cls):
        cls.engine.dispose()

    def setUp(self):
        self.db = Session(self.engine)
        self.db.query(RodizioFrotaORM).update({RodizioFrotaORM.ativo: False})
        self.db.query(AgendamentoORM).update({AgendamentoORM.status: "CANCELADO"})
        self.db.query(RotaPrincipalORM).update({RotaPrincipalORM.ativo: False})
        prefix = uuid4().hex[:8]
        self.rotas = []
        self.faculdades = []
        self.placas = ["AAA" + prefix[:4].upper(), "BBB" + prefix[:4].upper(), "CCC" + prefix[:4].upper()]
        for n in range(3):
            faculdade = FaculdadeORM(nome_faculdade=f"Faculdade QA {prefix} {n}", campus_faculdade="QA", ativo=True)
            self.db.add(faculdade)
            rota = RotaPrincipalORM(nome=f"Rota QA {prefix} {n}", horario_saida=time(6, 30), horario_retorno=time(17, 30), ativo=True, faculdades_ida=[faculdade], faculdades_volta=[faculdade])
            self.db.add(rota)
            self.db.add(OnibusORM(placa_onibus=self.placas[n], qtd_assentos=2, capacidade_maxima=1, ativo=True))
            self.rotas.append(rota)
            self.faculdades.append(faculdade)
        self.db.commit()
        self.service = RodizioService(self.db)
        self.inicio = date(2030, 1, 7)

    def tearDown(self):
        self.db.rollback()
        self.db.close()

    def payload(self, placas=None, semanas=3):
        return RodizioRequestDTO(data_inicio=self.inicio, semanas=semanas, itens=[
            {"rota_id":r.id,"onibus_id":p,"turno":t}
            for t in ("ida","volta")
            for r,p in zip(self.rotas, placas or self.placas)
        ])

    def reservar(self, dia, quantidade, volta=False, rota=0):
        for _ in range(quantidade):
            marker=uuid4().hex
            user=UsuarioORM(nome_completo="Pessoa QA",email=marker+"@example.com",senha="fixture-sem-login",ativo=True)
            arquivo=ArquivoORM(id=str(uuid4()),nome="Fixture QA",url="fixture://hu020/documento",tamanho_bytes=0)
            self.db.add_all([user,arquivo]);self.db.flush()
            aluno=AlunoORM(aluno_id=user.id,status_cadastro="ativado",faculdade_id=self.faculdades[rota].id_faculdade,id_comprovante_matricula=arquivo.id,id_comprovante_residencia=arquivo.id,data_nascimento=20000101,identificacao_genero="Prefiro não dizer",tem_filhos=False,curso="QA",raca="Prefiro não dizer",transgenero="Nao",termos_de_uso=True)
            self.db.add(aluno);self.db.flush()
            self.db.add(AgendamentoORM(aluno_id=user.id,data=dia,usa_ida=True,usa_volta=volta,ies_destino_id=self.faculdades[rota].id_faculdade,ies_origem_id=self.faculdades[rota].id_faculdade if volta else None,status="ATIVO"))
        self.db.commit()

    def test_previa_e_distribuicao_respeitam_permutacao_nos_dois_turnos(self):
        escolhidas=[self.placas[1],self.placas[0],self.placas[2]]
        q=self.payload(escolhidas);preview=self.service.preview(q)
        self.assertEqual([i["onibus_id"] for i in preview["escalas"][0]["itens"]],escolhidas*2)
        self.service.confirmar(q)
        diaria=AlocacaoService(self.db)
        for n,semana in enumerate(preview["escalas"]):
            dia=self.inicio+timedelta(days=n*7+2)
            for item in semana["itens"]:
                self.assertEqual(diaria._onibus_do_rodizio_na_semana(dia,item["rota_id"],item["turno"]),{item["onibus_id"]})
        self.assertIsNone(diaria._onibus_do_rodizio_na_semana(self.inicio-timedelta(days=1),self.rotas[0].id,"ida"))
        self.assertIsNone(diaria._onibus_do_rodizio_na_semana(self.inicio+timedelta(days=21),self.rotas[0].id,"ida"))

    def test_capacidade_usa_pico_diario_e_separa_turnos_e_semanas(self):
        self.reservar(self.inicio,3,volta=True)
        self.reservar(self.inicio+timedelta(days=1),4)
        self.reservar(self.inicio+timedelta(days=8),2)
        before=self.db.execute(text("SELECT count(*) FROM rodizio_frota")).scalar()
        out=self.service.preview(self.payload(semanas=2))
        r=self.rotas[0].id
        first={i["turno"]:i for i in out["escalas"][0]["itens"] if i["rota_id"]==r}
        self.assertEqual(first["ida"]["demanda_prevista"],4)  # pico, não 3+4
        self.assertEqual(first["volta"]["demanda_prevista"],3)
        self.assertIsNotNone(first["ida"]["alerta_capacidade"])
        self.assertIsNone(first["volta"]["alerta_capacidade"])
        second=next(i for i in out["escalas"][1]["itens"] if i["rota_id"]==r and i["turno"]=="ida")
        self.assertEqual(second["demanda_prevista"],2)
        self.assertEqual(self.db.execute(text("SELECT count(*) FROM rodizio_frota")).scalar(),before)

    def test_reserva_sem_rota_em_qualquer_dia_vira_erro_de_dominio(self):
        self.reservar(self.inicio+timedelta(days=4),1)
        self.rotas[0].ativo=False;self.db.commit()
        q=RodizioRequestDTO(data_inicio=self.inicio,itens=[{"rota_id":self.rotas[1].id,"onibus_id":self.placas[1]}])
        with self.assertRaises(RodizioError) as caught:self.service.preview(q)
        self.assertEqual(caught.exception.status_code,422)
        self.assertIn("Não foi encontrada rota ativa",str(caught.exception))

    def test_indice_impede_segundo_ativo_fora_do_servico(self):
        own=self.service.confirmar(self.payload())["configuracao"]
        self.db.add(RodizioFrotaORM(data_inicio=self.inicio,semanas=3,ativo=True))
        with self.assertRaises(IntegrityError):self.db.flush()
        self.db.rollback()
        self.assertEqual(self.service.obter_configuracao()["configuracao"],own)

    def test_falha_real_de_fk_desfaz_substituicao_e_itens(self):
        own=self.service.confirmar(self.payload())["configuracao"]
        with self.assertRaises(IntegrityError):self.service.confirmar(self.payload(list(reversed(self.placas))),usuario_id=2147483647)
        self.assertEqual(self.service.obter_configuracao()["configuracao"],own)

    def test_concorrencia_sem_ativo_e_com_ativo_devolve_a_propria_gravacao(self):
        for _ in range(4):
            barrier=threading.Barrier(2)
            payloads=[self.payload(self.placas),self.payload(list(reversed(self.placas)))]
            def confirmar(q):
                with Session(self.engine) as db:
                    barrier.wait()
                    return RodizioService(db).confirmar(q)["configuracao"]
            with ThreadPoolExecutor(max_workers=2) as pool:results=list(pool.map(confirmar,payloads))
            for q,result in zip(payloads,results):
                wanted=sorted([i.model_dump() for i in q.itens],key=lambda i:(i["rota_id"],i["turno"]))
                self.assertEqual(result["itens"],wanted)
            with Session(self.engine) as fresh:
                self.assertEqual(fresh.query(RodizioFrotaORM).filter(RodizioFrotaORM.ativo.is_(True)).count(),1)
                current=RodizioService(fresh).obter_configuracao()["configuracao"]
                self.assertIn(current["id"],[r["id"] for r in results])
