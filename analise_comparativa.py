#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Analise comparativa Itau - Financiamento Imobiliario
- Cenario 1: simulacao real do PDF (R$ 917.263,75 / 420m / SAC)
- Compara modalidades: TAXA FIXA vs TAXA VARIAVEL (Poupanca + spread)
- Cenario 2: estimativa para R$ 550.000 nas mesmas condicoes
"""

from dataclasses import dataclass


def brl(v: float) -> str:
    s = f"{abs(v):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"-R$ {s}" if v < 0 else f"R$ {s}"


@dataclass
class Cenario:
    nome: str
    principal: float
    taxa_anual: float
    n_meses: int
    seguro_mip_inicial: float = 205.24
    seguro_dfi: float = 74.27
    # MIP cai conforme saldo devedor cai. Usamos proporcionalidade ao saldo
    # como aproximacao (modelo do PDF tem incrementos por faixa etaria;
    # aqui simplificamos para estimativa).
    mip_proporcional_ao_saldo: bool = True


def simular(c: Cenario):
    i = c.taxa_anual / 12
    A = c.principal / c.n_meses  # amortizacao constante (SAC)
    saldo = c.principal
    tot_juros = 0.0
    tot_seguros = 0.0
    tot_parcelas = 0.0
    primeira = ultima = None
    for m in range(1, c.n_meses + 1):
        J = saldo * i
        # MIP aproximado proporcional ao saldo devedor (estimativa)
        if c.mip_proporcional_ao_saldo:
            mip = c.seguro_mip_inicial * (saldo / c.principal)
        else:
            mip = c.seguro_mip_inicial
        dfi = c.seguro_dfi
        parcela = A + J + mip + dfi
        tot_juros += J
        tot_seguros += mip + dfi
        tot_parcelas += parcela
        if m == 1:
            primeira = parcela
        if m == c.n_meses:
            ultima = parcela
        saldo -= A
    return {
        "nome": c.nome,
        "principal": c.principal,
        "taxa": c.taxa_anual,
        "n": c.n_meses,
        "amort": A,
        "primeira": primeira,
        "ultima": ultima,
        "tot_juros": tot_juros,
        "tot_seguros": tot_seguros,
        "tot_parcelas": tot_parcelas,
        "custo_total": c.principal + tot_juros + tot_seguros,
    }


def imprimir(r):
    print(f"\n--- {r['nome']} ---")
    print(f"  Principal          : {brl(r['principal'])}")
    print(f"  Taxa juros nominal : {r['taxa']*100:.2f}% a.a.  ({r['taxa']/12*100:.4f}% a.m.)")
    print(f"  Prazo              : {r['n']} meses ({r['n']/12:.1f} anos)")
    print(f"  Amortizacao/mes    : {brl(r['amort'])}  (constante)")
    print(f"  1a parcela         : {brl(r['primeira'])}")
    print(f"  Ultima parcela     : {brl(r['ultima'])}")
    print(f"  Total juros        : {brl(r['tot_juros'])}")
    print(f"  Total seguros      : {brl(r['tot_seguros'])}")
    print(f"  Soma parcelas      : {brl(r['tot_parcelas'])}")
    print(f"  Custo total        : {brl(r['custo_total'])}")
    print(f"  Multiplicador      : {r['custo_total']/r['principal']:.2f}x do principal")


def imprimir_comparativo(rfixa, rvar, label):
    print(f"\n>>> COMPARATIVO: {label}")
    delta_p = rvar["primeira"] - rfixa["primeira"]
    delta_t = rvar["custo_total"] - rfixa["custo_total"]
    print(f"  Diferenca 1a parcela (var - fixa): {brl(delta_p)}")
    print(f"  Diferenca custo total (var - fixa): {brl(delta_t)}")
    print(f"  Variacao no custo total          : {delta_t/rfixa['custo_total']*100:+.2f}%")


def main():
    # ====================================================================
    # PARAMETROS BASE (extraidos do PDF do Itau, simulacao 15/05/2026)
    # ====================================================================
    # Taxa fixa: a simulacao do PDF (10,21% a.a. nominal = 10,70% efetiva)
    # Taxa variavel: Poupanca (6,17% a.a. quando Selic > 8,5%) + spread Itau (~4,21%) = ~10,38% a.a.
    #   - estimativa: a taxa variavel varia mensalmente, esta e a foto inicial
    # CET (PDF): 11,31% a.a. - inclui seguros, TR e taxas administrativas
    TAXA_FIXA   = 0.1021   # 10,21% a.a. - do PDF
    TAXA_VAR    = 0.1038   # ~10,38% a.a. - estimativa Poupanca 6,17% + spread 4,21%
    TAXA_STRESS = 0.1150   # 11,50% a.a. - stress: Selic subindo, poupanca em alta

    # ====================================================================
    # CENARIO 1: Simulacao real do PDF (R$ 917.263,75)
    # ====================================================================
    print("=" * 70)
    print(" CENARIO 1 - SIMULACAO ITAU DO PDF (R$ 917.263,75 / 420 meses)")
    print("=" * 70)
    print(" Imovel: R$ 1.340.616,24  |  Entrada: R$ 423.352,49")
    print(" Renda informada: R$ 35.000  |  CET informado pelo Itau: 11,31% a.a.")

    pdf_fixa = simular(Cenario("Taxa FIXA (PDF Itau 10,21% a.a.)", 917_263.75, TAXA_FIXA, 420))
    pdf_var  = simular(Cenario("Taxa VARIAVEL (Poupanca + spread ~10,38% a.a.)", 917_263.75, TAXA_VAR, 420))
    pdf_str  = simular(Cenario("Stress Selic alta (~11,50% a.a.)", 917_263.75, TAXA_STRESS, 420))

    imprimir(pdf_fixa)
    imprimir(pdf_var)
    imprimir(pdf_str)
    imprimir_comparativo(pdf_fixa, pdf_var, "R$ 917.263,75 - fixa vs variavel inicial")
    imprimir_comparativo(pdf_fixa, pdf_str, "R$ 917.263,75 - fixa vs cenario de stress")

    # Comprometimento de renda na 1a parcela (renda R$ 35.000)
    renda = 35_000.0
    print(f"\n  Comprometimento renda 1a parcela (renda R$ 35.000):")
    print(f"    Fixa   : {pdf_fixa['primeira']/renda*100:.1f}%")
    print(f"    Variav.: {pdf_var['primeira']/renda*100:.1f}%")
    print(f"    Stress : {pdf_str['primeira']/renda*100:.1f}%")
    print(f"    Limite bancario tipico: 30% (Itau aceita ate 35% em alguns casos)")

    # ====================================================================
    # CENARIO 2: Estimativa para R$ 550.000
    # ====================================================================
    print("\n" + "=" * 70)
    print(" CENARIO 2 - ESTIMATIVA PARA R$ 550.000 (mesmas condicoes)")
    print("=" * 70)
    # Para R$ 550k, com imovel de R$ 1.340.616 a entrada subiria para R$ 790.616
    # Mantemos o mesmo formato: 420 meses SAC
    e550_fixa = simular(Cenario("Taxa FIXA (10,21% a.a.)",  550_000.00, TAXA_FIXA, 420))
    e550_var  = simular(Cenario("Taxa VARIAVEL (~10,38% a.a.)", 550_000.00, TAXA_VAR, 420))
    e550_str  = simular(Cenario("Stress (~11,50% a.a.)",     550_000.00, TAXA_STRESS, 420))

    imprimir(e550_fixa)
    imprimir(e550_var)
    imprimir(e550_str)
    imprimir_comparativo(e550_fixa, e550_var, "R$ 550.000 - fixa vs variavel inicial")
    imprimir_comparativo(e550_fixa, e550_str, "R$ 550.000 - fixa vs cenario de stress")

    print(f"\n  Comprometimento renda 1a parcela (renda R$ 35.000):")
    print(f"    Fixa   : {e550_fixa['primeira']/renda*100:.1f}%")
    print(f"    Variav.: {e550_var['primeira']/renda*100:.1f}%")
    print(f"    Stress : {e550_str['primeira']/renda*100:.1f}%")

    # Tambem mostramos versoes mais curtas para R$ 550k - prazo menor reduz juros total
    print("\n  -- Variando o prazo (Taxa fixa 10,21% / R$ 550.000) --")
    for n in (240, 300, 360, 420):
        r = simular(Cenario(f"{n} meses", 550_000.00, TAXA_FIXA, n))
        print(f"    {n}m ({n/12:.0f}a): 1a parcela {brl(r['primeira']):>15}  |  juros totais {brl(r['tot_juros']):>20}  |  custo {brl(r['custo_total']):>20}")

    # ====================================================================
    # SINTESE
    # ====================================================================
    print("\n" + "=" * 70)
    print(" SINTESE")
    print("=" * 70)
    delta_principal = 917_263.75 - 550_000.00
    delta_parcela = pdf_fixa["primeira"] - e550_fixa["primeira"]
    delta_juros = pdf_fixa["tot_juros"] - e550_fixa["tot_juros"]
    print(f"  Reduzir o financiado de R$ 917k para R$ 550k (-{brl(delta_principal)}):")
    print(f"    - 1a parcela cai {brl(delta_parcela)} ({delta_parcela/pdf_fixa['primeira']*100:.1f}%)")
    print(f"    - Juros totais caem {brl(delta_juros)} ({delta_juros/pdf_fixa['tot_juros']*100:.1f}%)")
    print(f"    - Comprometimento da renda cai de {pdf_fixa['primeira']/renda*100:.1f}% para {e550_fixa['primeira']/renda*100:.1f}%")
    print()
    print("  FIXA vs VARIAVEL:")
    print("    Taxa fixa: previsibilidade, parcela cai linearmente (SAC).")
    print("      Risco: se a Selic cair muito, voce 'paga caro' pelos juros antigos")
    print("      (pode renegociar / portabilidade depois).")
    print("    Taxa variavel (Poupanca+spread):")
    print("      Hoje (Selic alta) sai praticamente igual a fixa.")
    print("      Se Selic cair abaixo de 8,5%, poupanca passa a render 70% Selic")
    print("      -> taxa diminui automaticamente. Mas se Selic subir, parcela sobe.")
    print()
    print("  RECOMENDACAO INICIAL:")
    print("    Em ciclo de Selic alta (atual), TAXA VARIAVEL tende a ser melhor")
    print("    no medio prazo se houver expectativa de queda da Selic. TAXA FIXA")
    print("    e melhor se voce nao tolera oscilacao na parcela.")
    print("    Sempre solicitar a 'Tabela CET' completa do banco antes de assinar.")


if __name__ == "__main__":
    main()
