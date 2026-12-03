#!/usr/bin/env python3
"""Prepara a massa do teste de modo avião (HU-019 e HU-021) sobre a stack do teste de estresse.

Pré-requisito: `../estresse/estresse_capacidade.py` já rodou (cria os alunos estresseNN, o ônibus
e a rota). Este script cria, para HOJE: reservas de 3 alunos, a distribuição confirmada e 1
representante da instituição. A chamada da HU-021 só vale no dia exato da viagem (RN-014).

Uso: python3 preparar_massa.py [--api http://localhost:8160] [--aluno-representante 60]
"""
import argparse, json, sys, urllib.request, urllib.error
from datetime import date

ap = argparse.ArgumentParser()
ap.add_argument("--api", default="http://localhost:8160")
ap.add_argument("--admin-email", default="admin@gouce.app")
ap.add_argument("--admin-senha", default="GouceAdmin!2026#X7vQ")
ap.add_argument("--alunos-viagem", default="1,2,3")
ap.add_argument("--aluno-representante", type=int, default=60)
a = ap.parse_args()
HOJE = date.today().isoformat()


def req(m, p, t=None, j=None):
    h = {"Content-Type": "application/json"}
    if t:
        h["Authorization"] = "Bearer " + t
    r = urllib.request.Request(a.api + p, data=json.dumps(j).encode() if j is not None else None, headers=h, method=m)
    try:
        with urllib.request.urlopen(r, timeout=60) as x:
            return x.status, json.loads(x.read() or b"null")
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"null")


email = lambda n: f"estresse{n:02d}@estresse.gouce.app"
adm = req("POST", "/auth/login", None, {"email": a.admin_email, "senha": a.admin_senha})[1]["token_acesso"]
tok = lambda n: req("POST", "/auth/login", None, {"email": email(n), "senha": "Estresse@123"})[1]["token_acesso"]

for n in map(int, a.alunos_viagem.split(",")):
    st, b = req("POST", "/transporte/agendamentos", tok(n), {"data": HOJE, "usa_ida": True, "usa_volta": False, "ponto_embarque_id": 1, "ies_destino_id": 1})
    print(f"reserva hoje {email(n)}: HTTP {st}" + ("" if st < 300 or st == 409 else f" {b}") + (" (já existia)" if st == 409 else ""))

st, prev = req("GET", f"/alocacao-diaria/distribuicao-automatica?data={HOJE}", adm)
assert st == 200, prev
corpo = {"data": HOJE, "modo": "automatico", "alocacoes": [
    {"rota_id": x["rota_id"], "onibus_id": x["onibus_id"], "motorista_id": x["motorista_id"], "turno": x["turno"],
     "alunos": [{"agendamento_id": al["agendamento_id"], "tipo_lugar": al["tipo_lugar"]} for al in x["alunos"]]} for x in prev["alocacoes"]]}
st, b = req("POST", "/alocacao-diaria/distribuicao", adm, corpo)
print(f"distribuição de hoje confirmada: HTTP {st}", "" if st < 300 else b)

st, lista = req("GET", "/usuarios/alunos", adm)
lista = lista.get("data", lista) if isinstance(lista, dict) else lista
rep = next(x for x in lista if x["email"] == email(a.aluno_representante))
st, fac = req("GET", "/faculdades", adm)
fac = fac.get("data", fac) if isinstance(fac, dict) else fac
fid = next(f.get("id_faculdade") or f.get("id") for f in fac if f.get("sigla") == "STR")
st, b = req("POST", "/representantes/promover", adm, {"aluno_id": rep["id"], "faculdade_id": fid})
print(f"representante {email(a.aluno_representante)}: HTTP {st}", "" if st < 300 else b)
print(f"\nPronto para {HOJE}. Aluno (HU-019): {email(1)} | Representante (HU-021): {email(a.aluno_representante)} | senha: Estresse@123")
