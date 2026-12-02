#!/usr/bin/env python3
"""Teste de estresse de capacidade + tempo de resposta (Critérios de Sucesso 1 e 3).

Cenário: N alunos (padrão 60) reservam a MESMA viagem (mesma rota, dia e turno) e a frota
tem um único ônibus com `assentos + em_pe` lugares (padrão 46). Verifica que nenhuma
alocação passa da capacidade, pela API e direto no banco, e mede o tempo de resposta.

Uso:
  python3 estresse_capacidade.py --rotulo A --assentos 46 --em-pe 0
  python3 estresse_capacidade.py --rotulo B --assentos 40 --em-pe 6

Só biblioteca padrão. Não grava senha, token nem e-mail real: os alunos são fictícios
(`estresseNN@estresse.gouce.app`). Saída: JSON em `../evidencias/`.
"""
import argparse
import json
import statistics
import struct
import subprocess
import sys
import time
import urllib.error
import urllib.request
import uuid
import zlib
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("--api", default="http://localhost:8160")
ap.add_argument("--db", default="atu-criterios-db-1", help="container do PostgreSQL")
ap.add_argument("--rotulo", default="A")
ap.add_argument("--alunos", type=int, default=60)
ap.add_argument("--assentos", type=int, default=46)
ap.add_argument("--em-pe", type=int, default=0)
ap.add_argument("--data", default="2026-12-09", help="dia útil futuro da viagem")
ap.add_argument("--admin-email", default="admin@gouce.app")
ap.add_argument("--admin-senha", default="GouceAdmin!2026#X7vQ")
ap.add_argument("--limite-ms", type=int, default=3000, help="RNF-001")
args = ap.parse_args()

API = args.api
SENHA_ALUNO = "Estresse@123"
CAPACIDADE = args.assentos + args.em_pe
PLACA = "STR1A23"
resultado = {"cenario": args.rotulo, "alunos": args.alunos, "assentos": args.assentos,
             "em_pe": args.em_pe, "capacidade_total": CAPACIDADE, "data_viagem": args.data,
             "executado_em": datetime.now(timezone.utc).isoformat(timespec="seconds"),
             "passos": {}, "tempos_ms": {}, "verificacoes": []}


def png(cor):
    raw = b"".join(b"\x00" + bytes(cor) * 40 for _ in range(40))
    c = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    return (b"\x89PNG\r\n\x1a\n" + c(b"IHDR", struct.pack(">IIBBBBB", 40, 40, 8, 2, 0, 0, 0))
            + c(b"IDAT", zlib.compress(raw)) + c(b"IEND", b""))


def req(metodo, caminho, token=None, json_=None, form=None, timeout=60):
    """Devolve (status, corpo, tempo_ms)."""
    headers, corpo = {}, None
    if token:
        headers["Authorization"] = f"Bearer {token}"
    if json_ is not None:
        corpo = json.dumps(json_).encode()
        headers["Content-Type"] = "application/json"
    elif form is not None:
        b, partes = uuid.uuid4().hex, []
        for k, v in form.items():
            if isinstance(v, tuple):
                partes.append(f'--{b}\r\nContent-Disposition: form-data; name="{k}"; filename="{v[0]}"\r\n'
                              f"Content-Type: image/png\r\n\r\n".encode() + v[1] + b"\r\n")
            else:
                partes.append(f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode())
        corpo = b"".join(partes) + f"--{b}--\r\n".encode()
        headers["Content-Type"] = f"multipart/form-data; boundary={b}"
    r = urllib.request.Request(API + caminho, data=corpo, headers=headers, method=metodo)
    t0 = time.perf_counter()
    try:
        with urllib.request.urlopen(r, timeout=timeout) as resp:
            dados, st = resp.read(), resp.status
    except urllib.error.HTTPError as e:
        dados, st = e.read(), e.code
    except Exception as e:  # rede/timeout
        return 0, {"erro_rede": str(e)}, (time.perf_counter() - t0) * 1000
    ms = (time.perf_counter() - t0) * 1000
    try:
        return st, json.loads(dados or b"null"), ms
    except ValueError:
        return st, {"texto": dados[:200].decode("utf-8", "replace")}, ms


def sql(consulta):
    saida = subprocess.run(["docker", "exec", args.db, "psql", "-U", "postgres", "gouce", "-At", "-F", "|", "-c", consulta],
                           capture_output=True, text=True, check=True).stdout.strip()
    return [linha.split("|") for linha in saida.splitlines()] if saida else []


def pct(valores, p):
    v = sorted(valores)
    return round(v[min(len(v) - 1, int(round(p / 100 * (len(v) - 1))))], 1) if v else None


def resumo_tempos(nome, ms):
    if not ms:
        return
    r = {"n": len(ms), "min": round(min(ms), 1), "p50": pct(ms, 50), "p95": pct(ms, 95),
         "max": round(max(ms), 1), "media": round(statistics.mean(ms), 1),
         "acima_do_limite": sum(1 for x in ms if x > args.limite_ms)}
    resultado["tempos_ms"][nome] = r
    print(f"  tempo {nome:<34} n={r['n']:<3} p50={r['p50']:>8}ms p95={r['p95']:>8}ms max={r['max']:>8}ms  >{args.limite_ms}ms: {r['acima_do_limite']}")


def verifica(codigo, descricao, esperado, obtido, ok):
    resultado["verificacoes"].append({"id": codigo, "descricao": descricao, "esperado": esperado,
                                      "obtido": obtido, "resultado": "PASSOU" if ok else "FALHOU"})
    print(("  ✅ " if ok else "  ❌ ") + f"{codigo} {descricao} | esperado: {esperado} | obtido: {obtido}")
    return ok


def concorrente(funcoes, workers):
    """Dispara todas ao mesmo tempo (barreira simples) e devolve os resultados em ordem."""
    with ThreadPoolExecutor(max_workers=workers) as ex:
        return list(ex.map(lambda f: f(), funcoes))


# ---------------------------------------------------------------- 1. massa
print(f"== Cenário {args.rotulo}: {args.alunos} alunos, ônibus {args.assentos} assentos + {args.em_pe} em pé = {CAPACIDADE} lugares")
st, c, ms = req("POST", "/auth/login", json_={"email": args.admin_email, "senha": args.admin_senha})
assert st == 200, f"login admin falhou: {st} {c}"
ADM = c["token_acesso"]
resultado["tempos_ms"]["login_admin_unico"] = round(ms, 1)

st, c, _ = req("POST", "/faculdades", ADM, {"nome": "Instituição de Estresse", "sigla": "STR", "campus": "Campus Teste"})
assert st < 300, f"faculdade: {st} {c}"
st, lista, _ = req("GET", "/faculdades", ADM)
lista = lista.get("data", lista) if isinstance(lista, dict) else lista
FAC = next(f.get("id_faculdade") or f.get("id") for f in lista if f.get("sigla") == "STR")

st, c, _ = req("POST", "/bairros", ADM, {"nome_bairro": "Bairro Estresse", "pontos_de_parada": ["Ponto Estresse"]})
assert st < 300, f"bairro: {st} {c}"
BAIRRO = c["data"]["bairro_id"]
PONTO = c["data"]["pontos_de_parada"][0]["ponto_id"]

st, c, _ = req("POST", "/motoristas", ADM, {"nome": "Motorista Estresse", "telefone": "88999110099"})
assert st < 300, f"motorista: {st} {c}"
st, c, _ = req("POST", "/onibus", ADM, form={"placa": PLACA, "assentos": args.assentos, "capacidade_em_pe": args.em_pe,
                                             "apelido": "Onibus Estresse", "foto": ("onibus.png", png((30, 90, 200)))})
assert st < 300, f"ônibus: {st} {c}"
st, c, _ = req("POST", "/rotas-principais", ADM, {"nome": "Rota Estresse", "horario_saida": "06:30", "horario_retorno": "12:30",
                                                  "bairros_ids": [BAIRRO], "faculdades_ida_ids": [FAC], "faculdades_volta_ids": [FAC]})
assert st < 300, f"rota: {st} {c}"
resultado["passos"]["massa_base"] = "faculdade, bairro/ponto, 1 motorista, 1 ônibus e 1 rota criados pela API"


def letras(n):
    """1 -> 'Aa', 2 -> 'Ab'... (o cadastro não aceita número no nome)."""
    return chr(65 + (n - 1) // 26) + chr(97 + (n - 1) % 26)


def cadastrar(n):
    email = f"estresse{n:02d}@estresse.gouce.app"
    st, c, ms = req("POST", "/usuarios/cadastrar", form={
        "nome": f"Aluno Estresse {letras(n)}", "email": email, "senha": SENHA_ALUNO, "faculdade_id": FAC,
        "bairro_id": BAIRRO, "curso": "Curso Teste", "data_nascimento": "2003-05-10", "termos_de_uso": "true",
        "telefone": f"8899922{n:04d}", "identificacao_genero": "Mulher", "tem_filhos": "false", "transgenero": "Não",
        "raca": "Pardo", "semestre_atual": 3, "periodo_ingresso": "2025.1", "turno_curso": "Noturno",
        "comprovante_matricula": ("matricula.png", png((240, 240, 240))),
        "comprovante_residencia": ("residencia.png", png((220, 220, 200)))})
    if st >= 300:
        return {"n": n, "email": email, "erro": f"{st} {c}"}
    aid = c["data"]["id"]
    st2, c2, _ = req("PATCH", f"/usuarios/alunos/{aid}/aprovar", ADM)
    return {"n": n, "email": email, "id": aid, "ms_cadastro": ms, "aprovado": st2 < 300, "erro": None if st2 < 300 else f"{st2} {c2}"}


print("  cadastrando e aprovando alunos (10 em paralelo)...")
alunos = concorrente([lambda n=n: cadastrar(n) for n in range(1, args.alunos + 1)], 10)
erros = [a for a in alunos if a.get("erro")]
verifica("M-01", "alunos cadastrados e aprovados pela API", args.alunos, sum(1 for a in alunos if not a.get("erro")), not erros)
if erros:
    print(json.dumps(erros[:3], ensure_ascii=False, indent=1))
    sys.exit(1)
resumo_tempos("cadastro_aluno_POST_usuarios_cadastrar", [a["ms_cadastro"] for a in alunos])

# ---------------------------------------------------------------- 2. login simultâneo dos alunos
def entrar(a):
    st, c, ms = req("POST", "/auth/login", json_={"email": a["email"], "senha": SENHA_ALUNO})
    return {**a, "token": c.get("token_acesso") if st == 200 else None, "ms": ms, "st": st}


print("  login simultâneo dos alunos...")
alunos = concorrente([lambda a=a: entrar(a) for a in alunos], args.alunos)
resumo_tempos("login_aluno_simultaneo", [a["ms"] for a in alunos])
verifica("T-01", "login dos alunos responde 200", args.alunos, sum(1 for a in alunos if a["st"] == 200), all(a["st"] == 200 for a in alunos))

# ---------------------------------------------------------------- 3. reservas simultâneas (estresse)
print(f"  {args.alunos} reservas ao mesmo tempo para {args.data}...")


def reservar(a):
    st, c, ms = req("POST", "/transporte/agendamentos", a["token"], {
        "data": args.data, "usa_ida": True, "usa_volta": False, "ponto_embarque_id": PONTO, "ies_destino_id": FAC},
        timeout=20)
    return {**a, "res_st": st, "res_body": c, "res_ms": ms}


alunos = concorrente([lambda a=a: reservar(a) for a in alunos], args.alunos)
resumo_tempos("reserva_POST_agendamentos_rajada_de_60", [a["res_ms"] for a in alunos])
ok2xx = sum(1 for a in alunos if 200 <= a["res_st"] < 300)
sem_resposta = sum(1 for a in alunos if a["res_st"] == 0)
lentas = sum(1 for a in alunos if a["res_ms"] > args.limite_ms)
verifica("E-01", f"rajada de {args.alunos} reservas simultâneas: todas respondem 2xx em até {args.limite_ms} ms",
         f"{args.alunos} x 2xx, 0 acima do limite", f"{ok2xx} x 2xx, {sem_resposta} sem resposta em 20 s, {lentas} acima de {args.limite_ms} ms",
         ok2xx == args.alunos and lentas == 0)


def contar():
    return int(sql(f"select count(*) from agendamento where data='{args.data}' and status='ATIVO'")[0][0])


# O servidor segue processando o que o cliente abandonou: espera estabilizar para medir o que ficou gravado.
ini_espera, ultimo, estavel = time.time(), -1, time.time()
while time.time() - ini_espera < 240:
    atual = contar()
    if atual == args.alunos:
        break
    if atual != ultimo:
        ultimo, estavel = atual, time.time()
    elif time.time() - estavel > 20:
        break
    time.sleep(2)
gravadas_rajada = contar()
resultado["passos"]["reservas_gravadas_apos_rajada"] = gravadas_rajada
resultado["passos"]["segundos_ate_gravar_a_rajada"] = round(time.time() - ini_espera, 1)
for a in alunos:  # completa em fila o que a rajada não gravou, para o restante do teste
    if contar() >= args.alunos:
        break
    if not (200 <= a["res_st"] < 300):
        reservar(a)
agend_ids = [int(r[0]) for r in sql(f"select id from agendamento where data='{args.data}' and status='ATIVO' order by id")]
verifica("E-02", "agendamentos ativos gravados no banco (depois de completar em fila)", args.alunos, len(agend_ids), len(agend_ids) == args.alunos)

# ---------------------------------------------------------------- 4. prévia da distribuição
st, prev, ms = req("GET", f"/alocacao-diaria/distribuicao-automatica?data={args.data}", ADM)
resultado["tempos_ms"]["previa_distribuicao_automatica"] = round(ms, 1)
print(f"  prévia: HTTP {st} em {ms:.0f} ms")
assert st == 200, f"prévia: {st} {prev}"
alocs = prev["alocacoes"]
alocados = sum(len(a["alunos"]) for a in alocs)
sentados = sum(1 for a in alocs for al in a["alunos"] if al["tipo_lugar"] == "sentado")
empe = sum(1 for a in alocs for al in a["alunos"] if al["tipo_lugar"] == "em_pe")
exced = len(prev["excedentes_globais"])
verifica("P-01", "prévia não aloca acima da capacidade total", f"<= {CAPACIDADE}", alocados, alocados <= CAPACIDADE)
verifica("P-02", "prévia respeita assentos e lugares em pé", f"sentados <= {args.assentos} e em pé <= {args.em_pe}",
         f"sentados={sentados}, em pé={empe}", sentados <= args.assentos and empe <= args.em_pe)
verifica("P-03", "quem não coube vira excedente", args.alunos - CAPACIDADE, exced, exced == args.alunos - CAPACIDADE)
verifica("P-04", "ninguém some: alocados + excedentes = alunos", args.alunos, alocados + exced, alocados + exced == args.alunos)

# ---------------------------------------------------------------- 5. confirmação, inclusive em concorrência
def confirmar():
    corpo = {"data": args.data, "modo": "automatico", "alocacoes": [
        {"rota_id": a["rota_id"], "onibus_id": a["onibus_id"], "motorista_id": a["motorista_id"], "turno": a["turno"],
         "alunos": [{"agendamento_id": al["agendamento_id"], "tipo_lugar": al["tipo_lugar"]} for al in a["alunos"]]}
        for a in alocs]}
    return req("POST", "/alocacao-diaria/distribuicao", ADM, corpo)


try:
    confirmar_ok = True
    confs = concorrente([confirmar for _ in range(5)], 5)
except KeyError as e:
    confirmar_ok = False
    print("  prévia sem o campo", e, "- ver formato:", json.dumps(alocs[0])[:300])
    sys.exit(1)
resumo_tempos("confirmacao_distribuicao_5_simultaneas", [x[2] for x in confs])
codigos = [x[0] for x in confs]
verifica("C-01", "5 confirmações simultâneas do mesmo dia: nenhuma dá erro 5xx", "sem 5xx", f"status={codigos}",
         all(c < 500 for c in codigos) and any(c == 201 for c in codigos))

# ---------------------------------------------------------------- 6. conferência no banco (fonte da verdade)
linhas = sql(f"""
select ad.id, ad.onibus_id, o.qtd_assentos, o.capacidade_maxima,
       count(*) filter (where aa.status='ALOCADO') total,
       count(*) filter (where aa.status='ALOCADO' and aa.tipo_lugar='sentado') sentados,
       count(*) filter (where aa.status='ALOCADO' and aa.tipo_lugar='em_pe') em_pe
from alocacao_diaria ad join onibus o on o.placa_onibus=ad.onibus_id
left join alocacao_aluno aa on aa.alocacao_diaria_id=ad.id
where ad.data='{args.data}' group by ad.id, ad.onibus_id, o.qtd_assentos, o.capacidade_maxima""")
onibus_db = [{"alocacao_id": int(l[0]), "onibus": l[1], "assentos": int(l[2]), "em_pe_cap": int(l[3]), "total": int(l[4]),
              "sentados": int(l[5]), "em_pe": int(l[6])} for l in linhas]
resultado["banco_por_onibus"] = onibus_db
acima = [o for o in onibus_db if o["total"] > o["assentos"] + o["em_pe_cap"] or o["sentados"] > o["assentos"] or o["em_pe"] > o["em_pe_cap"]]
total_alocacoes = sum(o["total"] for o in onibus_db)
verifica("D-01", "BANCO: alocações acima da capacidade (assentos + em pé)", "0 de cada onibus", f"{len(acima)} de {len(onibus_db)} onibus", not acima)
verifica("D-02", "BANCO: ocupação do ônibus", f"{CAPACIDADE} (lotado)", sum(o["total"] for o in onibus_db), total_alocacoes == CAPACIDADE)
dup = sql(f"select aa.agendamento_id, aa.turno, count(*) from alocacao_aluno aa join alocacao_diaria ad on ad.id=aa.alocacao_diaria_id where ad.data='{args.data}' and aa.status='ALOCADO' group by aa.agendamento_id, aa.turno having count(*)>1")
verifica("D-03", "BANCO: nenhum aluno alocado duas vezes", 0, len(dup), not dup)
resultado["percentual_acima_da_capacidade"] = round(100 * sum(max(0, o["total"] - (o["assentos"] + o["em_pe_cap"])) for o in onibus_db) / max(1, total_alocacoes), 2)

# ---------------------------------------------------------------- 7. tentativas de furar a capacidade (modo manual)
def manual(qtd_sentados, qtd_em_pe):
    ids = agend_ids[: qtd_sentados + qtd_em_pe]
    sent, pe = ids[:qtd_sentados], ids[qtd_sentados:]
    rota = alocs[0]["rota_id"]
    corpo = {"data": args.data, "modo": "manual", "alocacoes": [{
        "rota_id": rota, "onibus_id": PLACA, "motorista_id": alocs[0]["motorista_id"], "turno": "ida",
        "alunos": [{"agendamento_id": i, "tipo_lugar": "sentado"} for i in sent] + [{"agendamento_id": i, "tipo_lugar": "em_pe"} for i in pe]}]}
    return req("POST", "/alocacao-diaria/distribuicao", ADM, corpo)


antes = sql(f"select count(*) from alocacao_aluno aa join alocacao_diaria ad on ad.id=aa.alocacao_diaria_id where ad.data='{args.data}'")[0][0]
ataques = [("X-01", f"tudo para 1 ônibus: {args.alunos} alunos sentados", args.alunos, 0),
           ("X-02", f"1 acima do total: {CAPACIDADE + 1} alunos", args.assentos + 1, args.em_pe),
           ("X-03", f"assentos estourados: {args.assentos + 1} sentados", args.assentos + 1, 0)]
if args.em_pe:
    ataques.append(("X-04", f"em pé estourados: {args.em_pe + 1} em pé", args.assentos, args.em_pe + 1))
tempos_ataque = []
for cod, desc, s, p in ataques:
    st, c, ms = manual(s, p)
    tempos_ataque.append(ms)
    msg = (c.get("error", {}) or {}).get("message") if isinstance(c, dict) else None
    verifica(cod, f"recusa distribuição manual com {desc}", "HTTP 4xx (nunca 2xx/5xx)", f"HTTP {st}" + (f' - "{msg}"' if msg else ""), 400 <= st < 500)
resumo_tempos("recusa_distribuicao_manual", tempos_ataque)
depois = sql(f"select count(*) from alocacao_aluno aa join alocacao_diaria ad on ad.id=aa.alocacao_diaria_id where ad.data='{args.data}'")[0][0]
verifica("X-05", "recusas não alteram o que já estava gravado (atomicidade)", f"{antes} linhas", f"{depois} linhas", antes == depois)

# ---------------------------------------------------------------- 8. tempos de resposta (RNF-001)
GRUPOS = {"normal": [], "rajada": []}


def medir(grupo, conc):
    def registra(nome, resp):
        resumo_tempos(f"{nome}__{grupo}", [x[2] for x in resp])
        GRUPOS[grupo].append(f"{nome}__{grupo}")
    n = min(conc, args.alunos)
    print(f"  --- leituras com {conc} simultâneas ({grupo})")
    mv = concorrente([lambda a=a: req("GET", f"/alocacao-diaria/minha-viagem?data={args.data}", a["token"]) for a in alunos[:max(n, 1)]], n)
    registra("minha_viagem_aluno", mv)
    registra("meus_agendamentos_aluno", concorrente([lambda a=a: req("GET", "/transporte/agendamentos/meus", a["token"]) for a in alunos[:n]], n))
    rid = alocs[0]["rota_id"]
    adm = lambda caminho: concorrente([lambda: req("GET", caminho, ADM) for _ in range(min(conc, 10))], min(conc, 10))
    registra("listar_alunos_admin", adm("/usuarios/alunos"))
    registra("rotas_do_dia_admin", adm(f"/alocacao-diaria/rotas-do-dia?data={args.data}"))
    registra("lista_embarque_admin", adm(f"/alocacao-diaria/lista-embarque?data={args.data}&rota_id={rid}"))
    registra("previa_distribuicao_admin", adm(f"/alocacao-diaria/distribuicao-automatica?data={args.data}"))
    registra("login_aluno", concorrente([lambda a=a: req("POST", "/auth/login", None, {"email": a["email"], "senha": SENHA_ALUNO}) for a in alunos[:n]], n))
    return mv


mv = medir("normal", 10)
verifica("T-02", "minha-viagem responde 200 para os alunos medidos", 10, sum(1 for x in mv if x[0] == 200), all(x[0] == 200 for x in mv))
mv = medir("rajada", args.alunos)
verifica("T-03", f"minha-viagem responde 200 na rajada de {args.alunos}", args.alunos, sum(1 for x in mv if x[0] == 200), all(x[0] == 200 for x in mv))


def acima(grupo):
    ts = [resultado["tempos_ms"][n] for n in GRUPOS[grupo]]
    return sum(t["acima_do_limite"] for t in ts), max(t["max"] for t in ts), sum(t["n"] for t in ts)


a_n, m_n, tot_n = acima("normal")
verifica("T-04", f"RNF-001 carga normal (10 simultâneas): nenhuma requisição acima de {args.limite_ms} ms", f"0 de {tot_n}", f"{a_n} acima; maior = {m_n} ms", a_n == 0)
a_r, m_r, tot_r = acima("rajada")
verifica("T-05", f"RNF-001 rajada de {args.alunos} simultâneas: nenhuma requisição acima de {args.limite_ms} ms", f"0 de {tot_r}", f"{a_r} acima; maior = {m_r} ms", a_r == 0)

# ---------------------------------------------------------------- saída
passou = sum(1 for v in resultado["verificacoes"] if v["resultado"] == "PASSOU")
resultado["resumo"] = {"verificacoes": len(resultado["verificacoes"]), "passou": passou,
                       "falhou": len(resultado["verificacoes"]) - passou}
saida = Path(__file__).resolve().parent.parent / "evidencias" / f"estresse-capacidade-cenario-{args.rotulo}.json"
saida.parent.mkdir(parents=True, exist_ok=True)
saida.write_text(json.dumps(resultado, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"\n== Cenário {args.rotulo}: {passou}/{len(resultado['verificacoes'])} verificações passaram | % acima da capacidade: {resultado['percentual_acima_da_capacidade']}%")
print(f"   evidência: {saida}")
sys.exit(0 if passou == len(resultado["verificacoes"]) else 2)
