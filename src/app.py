import streamlit as st
import pandas as pd
from sqlalchemy import text
import sys
import os
import time
from datetime import date, timedelta

# Adiciona o diretório raiz ao path para importar módulos internos
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.database import DatabaseConnection
from src.controllers import scale_controller

# =======================================================
# CONFIGURAÇÃO DA PÁGINA
# =======================================================
st.set_page_config(
    page_title="Escala360 - Gestão Inteligente",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded"
)

# =======================================================
# COMPONENTE VISUAL: WHATSAPP FLUTUANTE
# =======================================================
def add_whatsapp_button():
    """
    Adiciona o botão flutuante do WhatsApp via HTML/CSS injetado.
    Isso permite contato rápido com o RH/Suporte.
    """
    whatsapp_url = "https://wa.me/5511999999999?text=Ol%C3%A1%2C%20preciso%20de%20ajuda%20com%20o%20sistema%20de%20escalas."
    
    st.markdown(
        f"""
        <style>
        .whatsapp-float {{
            position: fixed;
            width: 60px;
            height: 60px;
            bottom: 40px;
            right: 40px;
            background-color: #25d366;
            color: #FFF;
            border-radius: 50px;
            text-align: center;
            font-size: 30px;
            box-shadow: 2px 2px 3px #999;
            z-index: 100;
            display: flex;
            align-items: center;
            justify-content: center;
            text-decoration: none;
            transition: all 0.3s ease-in-out;
        }}
        .whatsapp-float:hover {{
            background-color: #128C7E;
            transform: scale(1.1);
        }}
        .whatsapp-icon {{
            margin-top: 2px;
            filter: brightness(0) invert(1);
        }}
        </style>
        <a href="{whatsapp_url}" class="whatsapp-float" target="_blank" title="Falar com RH">
            <img class="whatsapp-icon" src="https://upload.wikimedia.org/wikipedia/commons/6/6b/WhatsApp.svg" width="35px" height="35px">
        </a>
        """,
        unsafe_allow_html=True
    )

# =======================================================
# CAMADA DE DADOS E ANALYTICS (QUERIES)
# =======================================================

@st.cache_resource
def get_db_engine():
    """Retorna a conexão com banco (cacheada para performance)."""
    return DatabaseConnection.get_engine()

def get_analytics(periodo="Mensal"):
    """
    Calcula todos os KPIs e busca dados para os gráficos do Dashboard.
    Aceita filtros: 'Diário', 'Semanal', 'Mensal'.
    """
    engine = get_db_engine()
    
    # Filtro de Data Dinâmico (SQL)
    date_filter = ""
    if periodo == "Diário":
        date_filter = "AND pl.data = CURDATE()"
    elif periodo == "Semanal":
        date_filter = "AND YEARWEEK(pl.data, 1) = YEARWEEK(CURDATE(), 1)"
    elif periodo == "Mensal":
        date_filter = "AND MONTH(pl.data) = MONTH(CURDATE()) AND YEAR(pl.data) = YEAR(CURDATE())"
    
    try:
        # KPI 1: Total de Plantões no período
        query_plantoes = f"SELECT COUNT(*) FROM plantoes pl WHERE 1=1 {date_filter}"
        
        # KPI 2: Profissionais Ativos (Total Geral)
        query_profs = "SELECT COUNT(*) FROM profissionais WHERE ativo = 1"
        
        # KPI 3: Taxa de Efetividade (Escalas sem substituição / Total)
        query_efetividade = f"""
            SELECT 
                (COUNT(e.id) - (SELECT COUNT(*) FROM substituicoes s WHERE s.status='aprovado')) 
                / NULLIF(COUNT(e.id), 0) * 100
            FROM escalas e 
            JOIN plantoes pl ON e.id_plantao = pl.id 
            WHERE e.status='ativo'
        """
        
        # Gráfico 1: Tendência (Linha do Tempo)
        query_trend = f"""
            SELECT 
                DATE_FORMAT(pl.data, '%d/%m') as dia,
                COUNT(e.id) as total_escalas,
                (SELECT COUNT(*) FROM substituicoes s WHERE s.id_escala_original = e.id) as total_trocas
            FROM escalas e
            JOIN plantoes pl ON e.id_plantao = pl.id
            WHERE e.status = 'ativo' {date_filter}
            GROUP BY pl.data
            ORDER BY pl.data ASC
        """
        
        # Gráfico 2: Padrão Semanal (Dia da Semana)
        query_week = f"""
            SELECT 
                CASE DAYOFWEEK(pl.data)
                    WHEN 1 THEN 'Dom' WHEN 2 THEN 'Seg' WHEN 3 THEN 'Ter'
                    WHEN 4 THEN 'Qua' WHEN 5 THEN 'Qui' WHEN 6 THEN 'Sex' WHEN 7 THEN 'Sab'
                END as dia_semana,
                COUNT(*) as qtd_trocas
            FROM substituicoes s
            JOIN escalas e ON s.id_escala_original = e.id
            JOIN plantoes pl ON e.id_plantao = pl.id
            WHERE s.status = 'aprovado' {date_filter}
            GROUP BY DAYOFWEEK(pl.data)
            ORDER BY DAYOFWEEK(pl.data)
        """
        
        # Gráfico 3: Risco de Burnout (Maior Carga Horária)
        query_burnout = f"""
            SELECT p.nome, COUNT(*) * 6 as total_horas 
            FROM escalas e 
            JOIN profissionais p ON e.id_profissional = p.id 
            JOIN plantoes pl ON e.id_plantao = pl.id
            WHERE e.status = 'ativo' {date_filter} 
            GROUP BY p.nome 
            ORDER BY total_horas DESC 
            LIMIT 8
        """

        # Executa Queries Escalares
        with engine.connect() as conn:
            kpi_plantoes = conn.execute(text(query_plantoes)).scalar() or 0
            kpi_profs = conn.execute(text(query_profs)).scalar() or 0
            taxa_efetividade = conn.execute(text(query_efetividade)).scalar() or 100.0

        # Executa Queries de Dataframe
        df_trend = pd.read_sql(query_trend, engine)
        df_week = pd.read_sql(query_week, engine)
        df_burnout = pd.read_sql(query_burnout, engine)
        
        return kpi_plantoes, kpi_profs, taxa_efetividade, df_trend, df_week, df_burnout

    except Exception as e:
        print(f"Erro no Analytics: {e}")
        # Retorna valores vazios seguros em caso de erro
        return 0, 0, 0, pd.DataFrame(), pd.DataFrame(), pd.DataFrame()

def listar_escalas_periodo(data_inicio, data_fim):
    """
    Busca escalas dentro de um range de datas para o calendário.
    Inclui informações sobre se houve substituição.
    """
    engine = get_db_engine()
    query = f"""
        SELECT 
            pl.data, 
            TIME_FORMAT(pl.hora_inicio, '%H:%i') as inicio, 
            TIME_FORMAT(pl.hora_fim, '%H:%i') as fim,
            p.nome as profissional, 
            p.cargo,
            case when pl.id_local = 1 then 'UTI' else 'Pronto Socorro' end as local,
            e.status,
            e.id as id_escala,
            p.id as id_prof_atual,
            pl.id as id_plantao,
            (SELECT COUNT(*) FROM substituicoes s WHERE s.id_escala_original = e.id AND s.status = 'aprovado') as foi_substituido
        FROM escalas e
        JOIN plantoes pl ON e.id_plantao = pl.id
        JOIN profissionais p ON e.id_profissional = p.id
        WHERE pl.data BETWEEN '{data_inicio}' AND '{data_fim}'
        ORDER BY pl.data ASC, pl.hora_inicio ASC
    """
    return pd.read_sql(query, engine)

def listar_auditoria():
    """Busca os últimos 50 registros de auditoria para a tela de compliance."""
    engine = get_db_engine()
    query = """
        SELECT 
            id, 
            entidade, 
            acao, 
            usuario, 
            DATE_FORMAT(data_hora, '%d/%m/%Y %H:%i') as data_hora 
        FROM auditoria 
        ORDER BY data_hora DESC 
        LIMIT 50
    """
    return pd.read_sql(query, engine)

def efetivar_troca_banco(id_escala, id_prof_antigo, id_prof_novo, nome_novo):
    """
    Realiza a transação atômica de troca no banco de dados.
    Garante consistência entre as tabelas Escalas e Substituições.
    """
    engine = get_db_engine()
    try:
        with engine.connect() as conn:
            # 1. Atualiza a escala oficial (troca o profissional)
            query_update = text("""
                UPDATE escalas 
                SET id_profissional = :novo_id, data_alocacao = NOW() 
                WHERE id = :escala_id
            """)
            conn.execute(query_update, {"novo_id": id_prof_novo, "escala_id": id_escala})
            
            # 2. Insere histórico na tabela de substituições
            query_insert = text("""
                INSERT INTO substituicoes 
                (id_escala_original, id_profissional_solicitante, id_profissional_substituto, status, data_solicitacao) 
                VALUES (:escala_id, :antigo_id, :novo_id, 'aprovado', NOW())
            """)
            conn.execute(query_insert, {"escala_id": id_escala, "antigo_id": id_prof_antigo, "novo_id": id_prof_novo})
            
            conn.commit()
            
        # 3. Registra auditoria
        scale_controller.registrar_auditoria("escala", id_escala, "troca_ia", f"Admin -> {nome_novo}")
        return True
    except Exception as e:
        st.error(f"Erro ao gravar no banco: {e}")
        return False

# =======================================================
# TELAS DO SISTEMA (VIEWS)
# =======================================================

def tela_dashboard():
    col_header, col_filter = st.columns([3, 1])
    col_header.header("📊 Dashboard Gerencial")
    
    # Filtro de Período
    periodo = col_filter.radio("Visão", ["Diário", "Semanal", "Mensal"], horizontal=True, index=2)
    st.markdown("---")
    
    # Busca Dados
    kpi_plantoes, kpi_profs, taxa, df_trend, df_week, df_burnout = get_analytics(periodo)
    
    # KPIs Superiores
    col1, col2, col3 = st.columns(3)
    col1.metric(f"Plantões Realizados ({periodo})", kpi_plantoes)
    col2.metric("Headcount Ativo", kpi_profs)
    
    # Delta visual para a taxa
    delta_color = "normal" if taxa > 90 else "inverse"
    col3.metric("Estabilidade da Escala", f"{taxa:.1f}%", 
                help="Percentual de escalas cumpridas sem necessidade de troca.",
                delta=f"{taxa-100:.1f}%", delta_color=delta_color)
    
    # Linha 2: Gráficos de Tendência
    st.markdown("### 📈 Análise de Estabilidade e Comportamento")
    col_g1, col_g2 = st.columns([2, 1])
    
    with col_g1:
        st.caption("Evolução: Escalas (Verde) vs. Incidentes (Vermelho)")
        if not df_trend.empty:
            st.line_chart(df_trend.set_index('dia')[['total_escalas', 'total_trocas']], color=["#4CAF50", "#FF5252"])
        else:
            st.info("Sem dados suficientes para tendência.")
            
    with col_g2:
        st.caption("Padrão de Ausência (Dia da Semana)")
        if not df_week.empty:
            st.bar_chart(df_week.set_index('dia_semana'), color="#FF9800")
        else:
            st.info("Sem substituições no período.")
            
    # Linha 3: Burnout
    st.markdown("### ⚠️ Monitor de Sobrecarga (Risco de Burnout)")
    if not df_burnout.empty:
        st.bar_chart(df_burnout.set_index('nome')['total_horas'], color="#2196F3")
    else:
        st.info("Sem dados de horas.")

def tela_calendario_integrado():
    st.header("📅 Calendário & Gestão de Escalas")
    st.markdown("Visualize as escalas e realize substituições diretamente na lista.")
    
    # Filtro de Data (Range)
    col_filter, _ = st.columns([2, 2])
    data_range = col_filter.date_input(
        "Selecione o Período de Visualização", 
        (date.today(), date.today() + timedelta(days=7)), 
        format="DD/MM/YYYY"
    )
    st.markdown("---")

    # Validação do Range de Datas
    if isinstance(data_range, tuple) and len(data_range) == 2:
        start_date, end_date = data_range
    elif isinstance(data_range, tuple) and len(data_range) == 1:
        start_date = end_date = data_range[0]
    else:
        st.info("Selecione um período válido.")
        return

    try:
        df = listar_escalas_periodo(start_date, end_date)
    except Exception as e:
        st.error("Erro ao buscar dados.")
        return

    if df.empty:
        st.warning("Nenhuma escala encontrada neste período.")
        return

    # Cabeçalho da Tabela Customizada (Grid Layout)
    h1, h2, h3, h4, h5, h6 = st.columns([1.5, 1, 1, 2, 1.5, 1])
    h1.markdown("**Data**")
    h2.markdown("**Início**")
    h3.markdown("**Fim**")
    h4.markdown("**Profissional**")
    h5.markdown("**Local**")
    h6.markdown("**Ação**")
    st.divider()

    # Renderiza Linhas do Calendário
    for idx, row in df.iterrows():
        # Destaque amarelo se foi substituído
        bg_style = "background-color: #fff8c4; padding: 5px; border-radius: 5px;" if row['foi_substituido'] > 0 else "padding: 5px;"
        
        with st.container():
            c1, c2, c3, c4, c5, c6 = st.columns([1.5, 1, 1, 2, 1.5, 1])
            
            c1.markdown(f"<div style='{bg_style}'>{row['data'].strftime('%d/%m/%Y')}</div>", unsafe_allow_html=True)
            c2.text(row['inicio'])
            c3.text(row['fim'])
            
            nome_display = f"{row['profissional']} ⚠️" if row['foi_substituido'] > 0 else row['profissional']
            c4.markdown(f"**{nome_display}**")
            c5.text(row['local'])
            
            # Botão de Troca Integrado
            if c6.button("🔄 Trocar", key=f"swap_{row['id_escala']}"):
                st.session_state['active_swap_data'] = row.to_dict()
                st.session_state['ia_suggestions'] = None # Limpa sugestões anteriores
                # Resetar flag de exceção ao abrir novo painel
                st.session_state['force_exception'] = False
                st.rerun()

    # --- PAINEL DE SUBSTITUIÇÃO (EXPANDÍVEL) ---
    if 'active_swap_data' in st.session_state:
        st.markdown("---")
        target = st.session_state['active_swap_data']
        
        with st.container(border=True):
            st.subheader(f"🛠️ Gerenciar Substituição: {target['profissional']}")
            st.caption(f"Plantão: {target['data'].strftime('%d/%m/%Y')} | {target['inicio']} - {target['fim']}")
            
            # Botões de Controle
            col_act, col_warn = st.columns([1, 3])
            
            # Checkbox para Exceção da Regra 3 (12h)
            ignorar_regra = col_warn.checkbox(
                "⚠️ Declarar Emergência (Ignorar Regra de 12h)", 
                value=st.session_state.get('force_exception', False),
                help="Permite substituição de última hora, ignorando a regra de antecedência mínima."
            )
            st.session_state['force_exception'] = ignorar_regra

            if col_act.button("🧠 IA Recomendação", type="primary"):
                with st.spinner("Verificando Regras de Negócio (40h, Conflitos, 12h)..."):
                    # Chama o Controller passando a flag de exceção
                    res = scale_controller.get_sugestoes_ia_com_regras(
                        target['id_plantao'], 
                        ignorar_antecedencia=ignorar_regra
                    )
                    st.session_state['ia_suggestions'] = res

            if col_act.button("❌ Cancelar / Fechar", type="secondary"):
                del st.session_state['active_swap_data']
                st.rerun()
            
            # Renderização dos Resultados da IA
            if st.session_state.get('ia_suggestions') is not None:
                df_sugestoes = st.session_state['ia_suggestions']
                
                # Caso 1: Erro de Regra de Negócio (Antecedência não autorizada)
                if not df_sugestoes.empty and 'error' in df_sugestoes.columns:
                    erro = df_sugestoes.iloc[0]
                    st.error(f"⛔ BLOQUEIO DE SEGURANÇA: {erro['msg']}")
                    if not ignorar_regra:
                        st.info("Para prosseguir com essa troca urgente, marque a opção 'Declarar Emergência' acima.")
                
                # Caso 2: Sucesso (Candidatos Válidos Encontrados)
                elif not df_sugestoes.empty:
                    st.markdown("#### 🎯 Melhores Candidatos (Ordenados por Menor Carga)")
                    cols_cards = st.columns(3)
                    
                    for i, (_, row_sug) in enumerate(df_sugestoes.iterrows()):
                        with cols_cards[i % 3]:
                            card = st.container(border=True)
                            card.markdown(f"**{row_sug['nome']}**")
                            
                            # VISUALIZAÇÃO DE CARGA HORÁRIA (Regra 4)
                            carga = row_sug['carga_atual']
                            limite = row_sug.get('limite_horas', 40.0)
                            
                            # Barra de progresso visual
                            progresso = min(carga / limite, 1.0)
                            if progresso < 0.8:
                                cor_barra = "green" 
                            else:
                                cor_barra = "red"
                            
                            card.markdown(f"🕒 Carga: **{carga:.1f}h** / {limite}h")
                            card.progress(progresso)
                            
                            # Score da IA
                            score = row_sug['match_score']
                            color = "green" if score > 80 else "orange"
                            card.markdown(f"IA Match: <span style='color:{color}'>{score:.1f}%</span>", unsafe_allow_html=True)
                            
                            if card.button("✅ Confirmar", key=f"confirm_{row_sug['id']}"):
                                sucesso = efetivar_troca_banco(
                                    target['id_escala'], 
                                    target['id_prof_atual'], 
                                    row_sug['id'], 
                                    row_sug['nome']
                                )
                                if sucesso:
                                    st.success("Troca realizada com sucesso!")
                                    time.sleep(1.5)
                                    del st.session_state['active_swap_data']
                                    del st.session_state['ia_suggestions']
                                    st.rerun()
                else:
                    st.warning("Nenhum candidato disponível (Todos violam conflito ou teto de 40h).")

def tela_auditoria():
    st.header("📝 Auditoria do Sistema")
    st.markdown("---")
    try:
        df = listar_auditoria()
        if not df.empty:
            st.dataframe(df, use_container_width=True, hide_index=True)
        else:
            st.info("Nenhum registro de auditoria encontrado.")
    except Exception as e:
        st.error("Erro ao carregar auditoria.")

def tela_documentacao():
    """Lê o arquivo Markdown gerado na pasta docs e exibe."""
    try:
        # Busca o arquivo documentation.md na pasta docs (um nível acima de src)
        doc_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'docs', 'documentation.md'))
        
        with open(doc_path, 'r', encoding='utf-8') as f:
            markdown_text = f.read()
            
        st.markdown(markdown_text)
    except FileNotFoundError:
        st.error("Arquivo de documentação não encontrado.")
        st.info("Certifique-se de que o arquivo 'documentation.md' está na pasta 'docs/' na raiz do projeto.")

# =======================================================
# MENU PRINCIPAL
# =======================================================
def main():
    # Injeta o botão WhatsApp em todas as telas
    add_whatsapp_button()
    
    st.sidebar.title("🏥 Escala360")
    
    menu = st.sidebar.radio(
        "Navegação", 
        ["Dashboard", "Calendário Integrado", "Auditoria", "Documentação"]
    )
    
    if menu == "Dashboard":
        tela_dashboard()
    elif menu == "Calendário Integrado":
        tela_calendario_integrado()
    elif menu == "Auditoria":
        tela_auditoria()
    elif menu == "Documentação":
        tela_documentacao()

if __name__ == "__main__":
    main()