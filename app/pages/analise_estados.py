import streamlit as st
from utils.estados import *
from utils.brasil import *
from datetime import date
from components.header import header
from components.warnings import choose_ano_i_warning
years = get_years()

st.session_state["gerar_relatorio_estados"] = True

lista_estados = [
    "acre", "alagoas", "amapa", "amazonas", "bahia", "ceara", 
    "distrito_federal", "espirito_santo", "goias", "maranhao", 
    "mato_grosso_do_sul", "mato_grosso", "minas_gerais", "para", 
    "paraiba", "parana", "pernambuco", "piaui", "rio_de_janeiro", 
    "rio_grande_do_norte", "rio_grande_do_sul", "rondonia", "roraima", 
    "santa_catarina", "sao_paulo", "sergipe", "tocantins"
]

header()

st.header('Analisador de focos por Estados')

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
    estados_selecionados = st.multiselect(
            label="Selecione os estados",
            placeholder="Seleciones os estados",
            options=lista_estados,
            format_func=lambda x: x.replace("_", " ").capitalize()
        )

if st.session_state.get("gerar_relatorio_estados"):
    if not ano_f:
        choose_ano_i_warning()

    ano_atual = date.today().year
    parcial = ano == ano_atual
    mes_final = mes_disponivel(incluir_mes_atual) if parcial else 12

    if parcial and incluir_mes_atual:
        st.caption(
            f"⚠️ {nome_mes(mes_final).capitalize()} está incompleto (dados até "
            f"{date.today().day}/{date.today().month}). Os Z-scores mensal e anual "
            "comparam um período parcial com meses completos e tendem a aparecer abaixo do real."
        )

    with st.spinner('Gerando Tabela...'):
        resultados = []
        dados_graficos = []
        tabelas_estados = {}

        for estado in lista_estados:
            res, tabela_estado = analisador_estado(
                estado, ano, ano_i, ano_f, incluir_mes_atual=incluir_mes_atual
            )
            resultados.append(res)
            tabelas_estados[estado] = tabela_estado

        df_estados = pd.DataFrame(resultados)

        df_estados[['Média histórica','Desvio histórico']] = df_estados[['Média histórica','Desvio histórico']].astype(int)
        num_cols = df_estados.select_dtypes(include='number').columns

        df_estados_style = (
            df_estados
            .style
            .apply(cor_linha, axis=1, ano=ano)
            .format({col: formato_br for col in num_cols})
        )
        st.dataframe(df_estados_style, height="content", use_container_width=True)

    if not estados_selecionados:
        st.stop()

    for estado in estados_selecionados:
        df_focos = ajusta_serie_temporal(preparar_focos(f"estados/{estado}.csv"))

        df_anual, media_anual, desvio_anual, _ = calcula_z_anual(
            df_focos, ano_i, ano_f,
            ano_selecionado=ano,
            incluir_mes_atual=incluir_mes_atual,
        )

        dados_graficos.append(
            (estado, df_anual, media_anual, desvio_anual, tabelas_estados[estado])
        )

    if parcial:
        st.subheader(f'📊 Relatório de {ano} (até {nome_mes(mes_final)})')
    else:
        st.subheader(f'📊 Relatório de {ano}')

    cols = st.columns(2)

    for i, (estado, df_anual_plot, media_anual, desvio_anual, tabela_estado) in enumerate(dados_graficos):
        col = cols[i % len(cols)]
        with col, st.container(border=True), st.spinner('Gerando gráfico...'):
            plot_annual_estados_graph(
                estado, df_anual_plot, media_anual, desvio_anual,
                ano_i, ano_f, ano_selecionado=ano
            )
            st.dataframe(tabela_estado, height="content", use_container_width=True)