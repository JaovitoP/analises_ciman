import streamlit as st
from datetime import date
from utils.functions import *
from utils.biomas import *
from utils.brasil import *
from components.header import header
from components.warnings import choose_ano_i_warning

years = get_years()

st.session_state["gerar_relatorio_brasil"] = True

header()

st.header('Analisador de focos no Brasil')
with st.sidebar:

    modo = st.segmented_control(
        "Período do ano atual",
        options=["Até Hoje", "Mês Completo"],
        default="Até Hoje",
    )

    incluir_mes_atual = modo != "Mês Completo"

    ano = st.selectbox(
        label="Selecione o ano",
        options=years,
        index=len(years) -1
    )

    default_year = 2010
    ano_i = st.selectbox(
        label="Selecione o ano de início",
        options=years,
        index=years.index(default_year)
    )
    
    available_years = [y for y in years if y >= ano_i + 2]

    default_year = 2024
    ano_f = st.selectbox(
        label="Selecione o ano de fim",
        options=available_years,
        index=available_years.index(default_year) if default_year in available_years else 0
    )

if st.session_state.get("gerar_relatorio_brasil"):
    if not ano_f:
        choose_ano_i_warning()
    cols = st.columns([4, 5])

    with st.spinner('Gerando relatório...'):
        df_focos = ajusta_serie_temporal(preparar_focos('paises/brasil.csv'))
        df_focos = df_focos[df_focos.index.year <=  date.today().year].copy()

        df_focos_var, stats = calcula_z_index(df_focos, ano_i, ano_f)
        df_focos_var = df_focos_var.drop(columns=['mean', 'mes', 'std'])

        df_anual, media_anual, desvio_anual, mes_final = calcula_z_anual(df_focos, ano_i, ano_f, ano_selecionado=ano, incluir_mes_atual=incluir_mes_atual)
        df_anual_plot = df_anual

        tabela = tabela_relatorio(df_focos_var, stats, ano)
        if ano == date.today().year:
         tabela = tabela[tabela.index <= mes_final]

        ano_atual = date.today().year
        if ano == ano_atual:
            st.subheader(f'📊 Relatório de {ano} (até {nome_mes(mes_final)})')
            if incluir_mes_atual:
                st.caption(
                    f"⚠️ {nome_mes(mes_final).capitalize()} está incompleto (dados até "
                    f"{date.today().day}/{date.today().month}). Os Z-scores mensal e anual "
                    "comparam um período parcial com meses completos e tendem a aparecer abaixo do real."
                )
        else:
            st.subheader(f'📊 Relatório de {ano}')

        df_brasil = pd.DataFrame(tabela)

        df_brasil[['Média histórica','Desvio histórico']] = df_brasil[['Média histórica','Desvio histórico']].astype(int)

        num_cols = df_brasil.select_dtypes(include='number').columns

        df_brasil_style = (
            df_brasil
            .style
            .apply(cor_linha, axis=1, ano=ano)
            .format({col: formato_br for col in num_cols})
        )

        altura = (len(df_brasil) + 1) * 35 + 3  # linhas + cabeçalho
        st.dataframe(df_brasil_style, height=altura, use_container_width=True)

    with st.container(border=True), st.spinner('Gerando gráfico...'):
        plot_annual_graph(df_anual_plot, media_anual, desvio_anual, ano_i, ano_f, ano_selecionado=ano)