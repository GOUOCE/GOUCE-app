import os
import sys
from datetime import date, datetime, timedelta

# Garante que o diretório raiz do backend esteja no sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.shared.infrastructure.db import SessionLocal, create_tables, sync_schema
from src.modulos.crud_basicos.domain.entities.faculdade import FaculdadeORM
from src.modulos.crud_basicos.domain.entities.bairro import BairroORM
from src.modulos.crud_basicos.domain.entities.ponto_de_parada import PontoDeParadaORM
from src.modulos.crud_basicos.domain.entities.onibus import OnibusORM
from src.modulos.motoristas.model.entities.motorista import MotoristaORM
from src.modulos.rotas.model.entities.rota_principal import RotaPrincipalORM
from src.modulos.rotas.model.entities.rota_complementar import RotaComplementarORM
from src.modulos.usuarios.model.entities.usuario import UsuarioORM
from src.modulos.usuarios.model.entities.aluno import AlunoORM
from src.modulos.agendamentos.model.entities.agendamento import AgendamentoORM
from src.modulos.arquivos.model.entities.arquivo import ArquivoORM


def povoar_dados_relatorio():
    create_tables()
    sync_schema()

    session = SessionLocal()
    try:
        print("🌱 Iniciando povoamento de dados para Relatórios Quantitativos...")

        # 1. Faculdades (IES)
        ufc = session.query(FaculdadeORM).filter(FaculdadeORM.sigla == "UFC").first()
        if not ufc:
            ufc = FaculdadeORM(sigla="UFC", nome_faculdade="Universidade Federal do Ceará", campus="Quixadá", ativo=True)
            session.add(ufc)

        ifce = session.query(FaculdadeORM).filter(FaculdadeORM.sigla == "IFCE").first()
        if not ifce:
            ifce = FaculdadeORM(sigla="IFCE", nome_faculdade="Instituto Federal do Ceará", campus="Quixadá", ativo=True)
            session.add(ifce)

        uece = session.query(FaculdadeORM).filter(FaculdadeORM.sigla == "UECE").first()
        if not uece:
            uece = FaculdadeORM(sigla="UECE", nome_faculdade="Universidade Estadual do Ceará", campus="Quixadá", ativo=True)
            session.add(uece)

        session.commit()

        # 2. Bairros e Pontos de Parada
        centro = session.query(BairroORM).filter(BairroORM.nome == "Centro").first()
        if not centro:
            centro = BairroORM(nome="Centro", ativo=True)
            session.add(centro)

        campo_novo = session.query(BairroORM).filter(BairroORM.nome == "Campo Novo").first()
        if not campo_novo:
            campo_novo = BairroORM(nome="Campo Novo", ativo=True)
            session.add(campo_novo)

        session.commit()

        ponto_centro = session.query(PontoDeParadaORM).filter(PontoDeParadaORM.nome == "Pça. Matriz").first()
        if not ponto_centro:
            ponto_centro = PontoDeParadaORM(nome="Pça. Matriz", bairro_id=centro.bairro_id, ativo=True)
            session.add(ponto_centro)

        ponto_campo_novo = session.query(PontoDeParadaORM).filter(PontoDeParadaORM.nome == "Ponto Campo Novo").first()
        if not ponto_campo_novo:
            ponto_campo_novo = PontoDeParadaORM(nome="Ponto Campo Novo", bairro_id=campo_novo.bairro_id, ativo=True)
            session.add(ponto_campo_novo)

        session.commit()

        # 3. Motoristas e Ônibus
        mot_jose = session.query(MotoristaORM).filter(MotoristaORM.telefone_hash == "hash_jose_001").first()
        if not mot_jose:
            mot_jose = MotoristaORM(nome_completo="José Almeida", telefone="88999990001", telefone_hash="hash_jose_001", ativo=True)
            session.add(mot_jose)

        mot_ana = session.query(MotoristaORM).filter(MotoristaORM.telefone_hash == "hash_ana_002").first()
        if not mot_ana:
            mot_ana = MotoristaORM(nome_completo="Ana Souza", telefone="88999990002", telefone_hash="hash_ana_002", ativo=True)
            session.add(mot_ana)

        onibus_07 = session.query(OnibusORM).filter(OnibusORM.placa_onibus == "QXD-1007").first()
        if not onibus_07:
            onibus_07 = OnibusORM(placa_onibus="QXD-1007", apelido_onibus="Ônibus 07", qtd_assentos=28, capacidade_maxima=34, ativo=True)
            session.add(onibus_07)

        onibus_12 = session.query(OnibusORM).filter(OnibusORM.placa_onibus == "QXD-1012").first()
        if not onibus_12:
            onibus_12 = OnibusORM(placa_onibus="QXD-1012", apelido_onibus="Ônibus 12", qtd_assentos=42, capacidade_maxima=50, ativo=True)
            session.add(onibus_12)

        session.commit()

        # 4. Rotas Principais
        rota1 = session.query(RotaPrincipalORM).filter(RotaPrincipalORM.nome == "Linha 01 - Centro").first()
        if not rota1:
            rota1 = RotaPrincipalORM(
                nome="Linha 01 - Centro",
                horario_saida="06:40",
                horario_retorno="17:40",
                ativo=True,
            )
            rota1.faculdades_ida = [ufc, uece]
            rota1.faculdades_volta = [ufc, uece]
            rota1.bairros = [centro]
            session.add(rota1)

        rota2 = session.query(RotaPrincipalORM).filter(RotaPrincipalORM.nome == "Linha 02 - Bairro Novo").first()
        if not rota2:
            rota2 = RotaPrincipalORM(
                nome="Linha 02 - Bairro Novo",
                horario_saida="06:40",
                horario_retorno="17:40",
                ativo=True,
            )
            rota2.faculdades_ida = [ufc, ifce]
            rota2.faculdades_volta = [ufc, ifce]
            rota2.bairros = [campo_novo]
            session.add(rota2)

        session.commit()

        # 5. Criar 5 Alunos para ter múltiplos agendamentos por dia
        arq1 = session.query(ArquivoORM).filter_by(id="arq_mat_01").first()
        if not arq1:
            arq1 = ArquivoORM(id="arq_mat_01", nome="mat.pdf", url="http://minio/mat.pdf", content_type="application/pdf", tamanho_bytes=100)
            session.add(arq1)

        arq2 = session.query(ArquivoORM).filter_by(id="arq_res_01").first()
        if not arq2:
            arq2 = ArquivoORM(id="arq_res_01", nome="res.pdf", url="http://minio/res.pdf", content_type="application/pdf", tamanho_bytes=100)
            session.add(arq2)

        session.commit()

        alunos_list = []
        for idx in range(1, 6):
            email = f"aluno.relatorio.{idx}@gouce.com.br"
            email_h = f"email_hash_teste_{idx}"
            u = session.query(UsuarioORM).filter(UsuarioORM.email_hash == email_h).first()
            if not u:
                u = UsuarioORM(
                    nome_completo=f"Aluno Relatorio {idx}",
                    email=email,
                    email_hash=email_h,
                    senha="senha_hash_teste",
                    ativo=True,
                )
                session.add(u)
                session.commit()

                al = AlunoORM(
                    aluno_id=u.id,
                    status_cadastro="APROVADO",
                    faculdade_id=ufc.id_faculdade,
                    bairro_id=centro.bairro_id,
                    id_comprovante_matricula="arq_mat_01",
                    id_comprovante_residencia="arq_res_01",
                    data_nascimento=20000101,
                    identificacao_genero="Cisgênero",
                    tem_filhos=False,
                    curso="Engenharia de Software",
                    raca="Parda",
                    transgenero="Não",
                )
                session.add(al)
                session.commit()
                alunos_list.append(al)
            else:
                al = session.query(AlunoORM).filter(AlunoORM.aluno_id == u.id).first()
                if al:
                    alunos_list.append(al)

        # 6. Agendamentos em Setembro e Outubro/2026
        datas_exemplo = [
            date(2026, 9, 1),
            date(2026, 9, 2),
            date(2026, 9, 3),
            date(2026, 9, 4),
            date(2026, 9, 5),
            date(2026, 10, 1),
            date(2026, 10, 2),
        ]

        qtd_criados = 0
        for dt in datas_exemplo:
            for i, al in enumerate(alunos_list):
                # Verifica se agendamento já existe para esta data
                ja_existe = session.query(AgendamentoORM).filter(
                    AgendamentoORM.aluno_id == al.aluno_id,
                    AgendamentoORM.data == dt,
                    AgendamentoORM.status == "ATIVO"
                ).first()

                if not ja_existe:
                    status_pres = "PRESENTE" if i < 4 else "FALTA"
                    ag = AgendamentoORM(
                        aluno_id=al.aluno_id,
                        data=dt,
                        usa_ida=True,
                        usa_volta=True,
                        ponto_embarque_id=ponto_centro.ponto_id,
                        ponto_desembarque_id=ponto_centro.ponto_id,
                        ies_destino_id=ufc.id_faculdade,
                        ies_origem_id=ufc.id_faculdade,
                        status="ATIVO",
                        presenca_status=status_pres,
                    )
                    session.add(ag)
                    qtd_criados += 1

        session.commit()
        print(f"🎉 Sucesso! Inseridos {qtd_criados} novos agendamentos para relatórios.")

    except Exception as e:
        session.rollback()
        print(f"❌ Erro ao povoar dados para relatórios: {e}")
    finally:
        session.close()


if __name__ == "__main__":
    povoar_dados_relatorio()
