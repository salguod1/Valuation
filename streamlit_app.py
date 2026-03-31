import streamlit as st
import pandas as pd
import numpy as np
from io import BytesIO

# Configuração da página
st.set_page_config(page_title="Valuation DCF Pro", layout="wide")

# --- Funções de Utilidade ---

def parse_numero_br(texto):
    """Converte texto formatado BR para float."""
    if not texto: return 0.0
    texto = str(texto).strip().replace("R$", "").replace(" ", "")
    percentual = "%" in texto
    texto = texto.replace("%", "")
    
    if texto.count(".") > 1:
        texto = texto.replace(".", "")
    if "," in texto and "." in texto:
        texto = texto.replace(".", "").replace(",", ".")
    elif "," in texto:
        texto = texto.replace(",", ".")
        
    try:
        valor = float(texto)
        return valor / 100 if percentual else valor
    except:
        return 0.0

def formatar_moeda_br(valor):
    """Formata para padrão brasileiro com parênteses para negativos."""
    if valor is None: return "Inválido"
    if valor < 0:
        return f"({abs(valor):,.0f})".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{valor:,.0f}".replace(",", "X").replace(".", ",").replace("X", ".")

def formatar_percent_br(valor):
    return f"{valor*100:,.2f}%".replace(".", ",")

def calcular_valuation(wacc, g, cash_flows, net_debt):
    if wacc <= g: return None
    
    pv_explicit = sum([fc / ((1 + wacc) ** (i + 1)) for i, fc in enumerate(cash_flows)])
    last_fc = cash_flows[-1]
    terminal_value = (last_fc * (1 + g)) / (wacc - g)
    pv_terminal = terminal_value / ((1 + wacc) ** len(cash_flows))
    
    firm_value = pv_explicit + pv_terminal
    equity_value = firm_value - net_debt
    
    return {
        "pv_explicit": pv_explicit,
        "terminal_value": terminal_value,
        "pv_terminal": pv_terminal,
        "firm_value": firm_value,
        "equity_value": equity_value
    }

# --- Interface Streamlit ---

st.title("Valuation DCF Pro 📈")
st.markdown("---")

# Sidebar para Inputs
with st.sidebar:
    st.header("Configurações")
    
    fcs_input = st.text_area(
        "Fluxos de Caixa (Anuais)", 
        value="-153848, 74772, 84979, 87606, 90256, 93246, 96356, 99590, 102954, 106453",
        help="Separe por vírgula ou nova linha"
    )
    
    net_debt_input = st.text_input("Dívida Líquida (Net Debt)", value="1.116.206")
    
    col1, col2 = st.columns(2)
    wacc_input = col1.text_input("WACC Base", value="19,10%")
    g_input = col2.text_input("Cresc. g", value="2,0%")
    
    st.markdown("### Sensibilidade")
    col3, col4 = st.columns(2)
    wacc_int_input = col3.text_input("Intervalo WACC", value="5,0%")
    g_int_input = col4.text_input("Intervalo g", value="0,5%")
    
    pontos = st.number_input("Pontos da Grade", value=5, step=2, min_value=3)

# Processamento de Dados
fcs = [parse_numero_br(x) for x in fcs_input.replace("\n", ",").split(",") if x.strip()]
net_debt = parse_numero_br(net_debt_input)
wacc_base = parse_numero_br(wacc_input)
g_base = parse_numero_br(g_input)
wacc_int = parse_numero_br(wacc_int_input)
g_int = parse_numero_br(g_int_input)

# Cálculo Cenário Base
res = calcular_valuation(wacc_base, g_base, fcs, net_debt)

if res:
    # Dashboard de Resultados
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("VP Fluxos Explícitos", formatar_moeda_br(res['pv_explicit']))
    c2.metric("VP Perpetuidade", formatar_moeda_br(res['pv_terminal']))
    c3.metric("Firm Value", formatar_moeda_br(res['firm_value']))
    c4.metric("Equity Value", formatar_moeda_br(res['equity_value']), delta_color="normal")

    st.markdown("---")
    
    # Detalhamento e Sensibilidade
    col_left, col_right = st.columns([1, 2])
    
    with col_left:
        st.subheader("Detalhamento Base")
        detalhes = {
            "Item": ["VP Fluxos", "VP Perpetuidade", "Firm Value", "Net Debt", "Equity Value"],
            "Valor (R$ mil)": [
                formatar_moeda_br(res['pv_explicit']),
                formatar_moeda_br(res['pv_terminal']),
                formatar_moeda_br(res['firm_value']),
                f"({formatar_moeda_br(abs(net_debt))})",
                formatar_moeda_br(res['equity_value'])
            ]
        }
        st.table(pd.DataFrame(detalhes))

    with col_right:
        st.subheader("Análise de Sensibilidade")
        
        offset = pontos // 2
        wacc_range = [wacc_base + (i - offset) * wacc_int for i in range(pontos)]
        g_range = [g_base + (i - offset) * g_int for i in range(pontos)]
        
        sens_data = []
        for g in g_range:
            row = []
            for wacc in wacc_range:
                val = calcular_valuation(wacc, g, fcs, net_debt)
                row.append(val['equity_value'] if val else None)
            sens_data.append(row)
            
        df_sens = pd.DataFrame(
            sens_data, 
            index=[formatar_percent_br(g) for g in g_range],
            columns=[formatar_percent_br(w) for w in wacc_range]
        )
        
        st.dataframe(df_sens.applymap(formatar_moeda_br), use_container_width=True)
        
        # Exportação CSV
        csv = df_sens.to_csv().encode('utf-8')
        st.download_button(
            label="Baixar Sensibilidade (CSV)",
            data=csv,
            file_name='sensibilidade_valuation.csv',
            mime='text/csv',
        )

else:
    st.error("Erro nos parâmetros: WACC deve ser maior que g.")

st.caption("Desenvolvido para análise financeira profissional. Padrão R$ mil.")
