#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Acompanhamento de Financiamento SAC"""

import json
import os
import sys
from datetime import date


# ── Configuracao (edite aqui) ─────────────────────────────────────────────────
PRINCIPAL      = 967_263.75
TAXA_ANUAL     = 0.127
TAXA_MENSAL    = TAXA_ANUAL / 12
N_MESES        = 360
DATA_INICIO    = date(2026, 6, 1)
SEGURO_MENSAL  = 0.0   # MIP + DFI — preencha apos assinar o contrato
ARQUIVO_DADOS  = os.path.join(os.path.dirname(__file__), "pagamentos.json")


# ── Utilitarios ───────────────────────────────────────────────────────────────
def _add_meses(d, n):
    m = (d.month - 1 + n) % 12 + 1
    a = d.year + (d.month - 1 + n) // 12
    return date(a, m, 1)

def _brl(v):
    neg = v < 0
    s = f"{abs(v):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"-R$ {s}" if neg else f"R$ {s}"

def _sep(char="-", n=66):
    print(char * n)

def _mes_corrente():
    hoje = date.today()
    return max(1, min((hoje.year - DATA_INICIO.year)*12 + hoje.month - DATA_INICIO.month + 1, N_MESES))


# ── Calculo SAC ───────────────────────────────────────────────────────────────
def parcela_sac(mes):
    A = PRINCIPAL / N_MESES
    S = PRINCIPAL - (mes - 1) * A
    J = S * TAXA_MENSAL
    P = A + J + SEGURO_MENSAL
    return {
        "mes":           mes,
        "data":          _add_meses(DATA_INICIO, mes - 1).strftime("%m/%Y"),
        "saldo_inicial": round(S, 2),
        "amortizacao":   round(A, 2),
        "juros":         round(J, 2),
        "seguro":        round(SEGURO_MENSAL, 2),
        "parcela":       round(P, 2),
        "saldo_final":   round(S - A, 2),
    }

def tabela_completa():
    return [parcela_sac(m) for m in range(1, N_MESES + 1)]


# ── Persistencia ──────────────────────────────────────────────────────────────
def _carregar():
    if os.path.exists(ARQUIVO_DADOS):
        with open(ARQUIVO_DADOS, "r", encoding="utf-8") as f:
            return json.load(f)
    return []

def _salvar(dados):
    with open(ARQUIVO_DADOS, "w", encoding="utf-8") as f:
        json.dump(dados, f, ensure_ascii=False, indent=2)

def registrar(mes, valor, data_pgto=None):
    dados = _carregar()
    if data_pgto is None:
        data_pgto = date.today().isoformat()
    for p in dados:
        if p["mes"] == mes:
            p.update(valor_pago=round(valor, 2), data_pagamento=data_pgto)
            _salvar(dados)
            print(f"Mes {mes} atualizado: {_brl(valor)}")
            return
    dados.append(dict(mes=mes, valor_pago=round(valor, 2), data_pagamento=data_pgto))
    dados.sort(key=lambda x: x["mes"])
    _salvar(dados)
    print(f"Pagamento do mes {mes} registrado: {_brl(valor)}")


# ── Relatorios ────────────────────────────────────────────────────────────────
def cmd_resumo():
    tab = tabela_completa()
    A   = PRINCIPAL / N_MESES
    tj  = sum(p["juros"] for p in tab)
    ts  = SEGURO_MENSAL * N_MESES
    tc  = PRINCIPAL + tj + ts

    _sep("=")
    print("  FINANCIAMENTO SAC — RESUMO GERAL")
    _sep("=")
    print(f"  Valor financiado   : {_brl(PRINCIPAL)}")
    print(f"  Taxa de juros      : {TAXA_ANUAL*100:.2f}% a.a.  ({TAXA_MENSAL*100:.6f}% a.m.)")
    print(f"  Prazo              : 360 meses (30 anos)")
    print(f"  Inicio             : {DATA_INICIO.strftime('%m/%Y')}")
    print(f"  Termino            : {_add_meses(DATA_INICIO, 359).strftime('%m/%Y')}")
    _sep()
    print(f"  Amortizacao / mes  : {_brl(A)}  (constante)")
    print(f"  1a parcela         : {_brl(tab[0]['parcela'])}")
    print(f"  Ultima parcela     : {_brl(tab[-1]['parcela'])}")
    if SEGURO_MENSAL > 0:
        print(f"  Seguro mensal      : {_brl(SEGURO_MENSAL)}  (MIP + DFI)")
    _sep()
    print(f"  Total de juros     : {_brl(tj)}")
    if SEGURO_MENSAL > 0:
        print(f"  Total de seguros   : {_brl(ts)}")
    print(f"  Custo total        : {_brl(tc)}")
    _sep("=")


def cmd_relatorio():
    tab    = tabela_completa()
    mc     = _mes_corrente()
    dados  = _carregar()
    d_idx  = {p["mes"]: p for p in dados}
    p_mes  = tab[mc - 1]
    pgto   = d_idx.get(mc)
    A      = PRINCIPAL / N_MESES
    n_pago = len(dados)

    _sep("=")
    print(f"  RELATORIO SAC — {date.today().strftime('%m/%Y')}")
    _sep("=")
    print(f"  Mes do financiamento : {mc} / 360  ({mc/360*100:.1f}% decorrido)")
    print(f"  Saldo devedor        : {_brl(p_mes['saldo_inicial'])}")
    _sep()
    print(f"  PARCELA PREVISTA     : {_brl(p_mes['parcela'])}")
    print(f"    Amortizacao        : {_brl(p_mes['amortizacao'])}")
    print(f"    Juros              : {_brl(p_mes['juros'])}")
    if SEGURO_MENSAL > 0:
        print(f"    Seguro             : {_brl(p_mes['seguro'])}")
    _sep()
    if pgto:
        diff   = pgto["valor_pago"] - p_mes["parcela"]
        status = "PAGO" if abs(diff) < 0.02 else ("PAGO A MAIS" if diff > 0 else "PAGO A MENOS")
        print(f"  Status               : {status}")
        print(f"  Valor pago           : {_brl(pgto['valor_pago'])}")
        print(f"  Data pagamento       : {pgto.get('data_pagamento','—')}")
        if abs(diff) >= 0.02:
            print(f"  Diferenca            : {_brl(diff)}")
    else:
        print(f"  Status               : *** AGUARDANDO PAGAMENTO ***")
        print(f"  Vencimento previsto  : 1o dia util de {p_mes['data']}")
    _sep()
    print(f"  Parcelas pagas       : {n_pago} / 360  ({n_pago/360*100:.1f}%)")
    saldo_atual = max(PRINCIPAL - n_pago * A, 0)
    print(f"  Saldo atual          : {_brl(saldo_atual)}")
    _sep()
    print("  PROXIMAS 4 PARCELAS:")
    for m in range(mc, min(mc + 4, N_MESES + 1)):
        pp   = tab[m - 1]
        mark = " <- ESTE MES" if m == mc else (" [PAGO]" if m in d_idx else "")
        print(f"    {pp['data']} : {_brl(pp['parcela'])}{mark}")
    _sep("=")


def cmd_tabela(ini=1, fim=12):
    hdr = f"{'Mes':>4}  {'Data':>7}  {'Saldo Inicial':>16}  {'Amortizacao':>14}  {'Juros':>14}  {'Parcela':>14}"
    print()
    print(hdr)
    _sep("-", len(hdr))
    for m in range(ini, fim + 1):
        p  = parcela_sac(m)
        def f(v): return f"{v:>14,.2f}".replace(",","X").replace(".",",").replace("X",".")
        si = f"{p['saldo_inicial']:>16,.2f}".replace(",","X").replace(".",",").replace("X",".")
        print(f"  {p['mes']:>3}  {p['data']:>7}  {si}  {f(p['amortizacao'])}  {f(p['juros'])}  {f(p['parcela'])}")
    print()


def cmd_historico():
    dados = _carregar()
    if not dados:
        print("Nenhum pagamento registrado ainda.")
        return
    tab = tabela_completa()
    print(f"\n{'Mes':>4}  {'Data Pgto':>10}  {'Valor Pago':>16}  {'Previsto':>16}  {'Diferenca':>12}")
    _sep("-", 66)
    for p in dados:
        prev = tab[p["mes"]-1]["parcela"]
        diff = p["valor_pago"] - prev
        def f(v): return f"{v:>14,.2f}".replace(",","X").replace(".",",").replace("X",".")
        sinal = "+" if diff >= 0 else ""
        print(f"  {p['mes']:>3}  {p.get('data_pagamento',''):>10}  R$ {f(p['valor_pago'])}  R$ {f(prev)}  {sinal}{f(diff)}")
    print()


def cmd_anual(ano_financ=1):
    tab   = tabela_completa()
    ini   = (ano_financ - 1) * 12 + 1
    fim   = min(ano_financ * 12, N_MESES)
    dados = {p["mes"]: p for p in _carregar()}

    print(f"\n  ANO {ano_financ} DO FINANCIAMENTO")
    _sep()
    tj = ta = tp = 0
    for m in range(ini, fim + 1):
        p   = tab[m - 1]
        pgto = dados.get(m)
        pago = f"  {_brl(pgto['valor_pago'])}" if pgto else "  (nao registrado)"
        tj += p["juros"]
        ta += p["amortizacao"]
        tp += p["parcela"]
    print(f"  Total amortizado   : {_brl(ta)}")
    print(f"  Total de juros     : {_brl(tj)}")
    print(f"  Total parcelas     : {_brl(tp)}")
    print(f"  Saldo inicio ano   : {_brl(tab[ini-1]['saldo_inicial'])}")
    print(f"  Saldo fim ano      : {_brl(tab[fim-1]['saldo_final'])}")
    _sep()


# ── CLI ───────────────────────────────────────────────────────────────────────
AJUDA = """
Uso: python financiamento_sac.py <comando> [args]

Comandos:
  resumo                  Resumo geral do financiamento
  relatorio               Relatorio do mes corrente
  tabela [ini] [fim]      Tabela SAC (padrao: meses 1 a 12)
  anual [ano]             Resumo por ano do financiamento (padrao: ano 1)
  pagar <mes> <valor>     Registra o pagamento do mes
  historico               Lista todos os pagamentos registrados

Exemplos:
  python financiamento_sac.py resumo
  python financiamento_sac.py tabela 1 24
  python financiamento_sac.py pagar 1 12923.72
  python financiamento_sac.py anual 2
"""

CMDS = {
    "resumo":    lambda: cmd_resumo(),
    "relatorio": lambda: cmd_relatorio(),
    "tabela":    lambda: cmd_tabela(int(sys.argv[2]) if len(sys.argv)>2 else 1,
                                    int(sys.argv[3]) if len(sys.argv)>3 else 12),
    "anual":     lambda: cmd_anual(int(sys.argv[2]) if len(sys.argv)>2 else 1),
    "pagar":     lambda: (registrar(int(sys.argv[2]), float(sys.argv[3].replace(",",".")))
                          if len(sys.argv)>=4 else print("Uso: pagar <mes> <valor>")),
    "historico": lambda: cmd_historico(),
}

if __name__ == "__main__":
    cmd = sys.argv[1].lower() if len(sys.argv) > 1 else "resumo"
    if cmd in CMDS:
        CMDS[cmd]()
    else:
        print(AJUDA)
