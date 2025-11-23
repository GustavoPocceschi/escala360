import pandas as pd
from datetime import datetime, timedelta
import sys
import os
from sqlalchemy import text

# Ajuste de path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from database import DatabaseConnection
from models.predictor import AIService

ai_service = AIService()

def registrar_auditoria(entidade, id_entidade, acao, usuario="sistema"):
    try:
        engine = DatabaseConnection.get_engine()
        with engine.connect() as conn:
            query = text("""
                INSERT INTO auditoria (entidade, id_entidade, acao, usuario, data_hora)
                VALUES (:entidade, :id_entidade, :acao, :usuario, NOW())
            """)
            conn.execute(query, {"entidade": entidade, "id_entidade": id_entidade, "acao": acao, "usuario": usuario})
            conn.commit()
    except Exception as e: print(f"❌ Falha auditoria: {e}")

def check_conflito_horario(id_profissional, data_plantao, hora_inicio, hora_fim):
    engine = DatabaseConnection.get_engine()
    query = """
        SELECT pl.hora_inicio, pl.hora_fim 
        FROM escalas e JOIN plantoes pl ON e.id_plantao = pl.id
        WHERE e.id_profissional = %s AND pl.data = %s AND e.status = 'ativo'
    """
    df_agenda = pd.read_sql(query, engine, params=(id_profissional, data_plantao))
    if df_agenda.empty: return False

    # Normaliza horários
    try:
        novo_inicio = pd.to_timedelta(str(hora_inicio))
        novo_fim = pd.to_timedelta(str(hora_fim))
        # Se cruzar meia-noite (ex: 19h as 07h), ajusta fim
        if novo_fim < novo_inicio: novo_fim += timedelta(days=1)

        for _, row in df_agenda.iterrows():
            exist_inicio = pd.to_timedelta(str(row['hora_inicio']))
            exist_fim = pd.to_timedelta(str(row['hora_fim']))
            if exist_fim < exist_inicio: exist_fim += timedelta(days=1)

            # Lógica de intersecção
            if (novo_inicio < exist_fim) and (novo_fim > exist_inicio):
                return True
    except: pass
    return False

def calcular_horas_semana(id_profissional, data_referencia):
    """
    Calcula horas acumuladas na semana corrigindo plantões noturnos.
    """
    engine = DatabaseConnection.get_engine()
    data_obj = pd.to_datetime(data_referencia)
    inicio_semana = data_obj - timedelta(days=data_obj.dayofweek)
    fim_semana = inicio_semana + timedelta(days=6)
    
    query = """
        SELECT pl.hora_inicio, pl.hora_fim
        FROM escalas e JOIN plantoes pl ON e.id_plantao = pl.id
        WHERE e.id_profissional = %s AND pl.data BETWEEN %s AND %s AND e.status = 'ativo'
    """
    df = pd.read_sql(query, engine, params=(id_profissional, inicio_semana.date(), fim_semana.date()))
    
    total_segundos = 0
    for _, row in df.iterrows():
        try:
            # CORREÇÃO DO BUG DAS HORAS NEGATIVAS
            t_inicio = pd.to_timedelta(str(row['hora_inicio']))
            t_fim = pd.to_timedelta(str(row['hora_fim']))
            
            # Se fim for menor que inicio (ex: 07:00 < 19:00), significa dia seguinte
            if t_fim < t_inicio:
                t_fim += timedelta(days=1) # Adiciona 24h
                
            delta = t_fim - t_inicio
            total_segundos += delta.total_seconds()
        except:
            continue
        
    return total_segundos / 3600

def check_antecedencia(data_plantao, hora_inicio):
    """Regra 3: Valida 12h de antecedência com rigor."""
    try:
        # Garante que data é string YYYY-MM-DD
        d_str = str(data_plantao)
        # Garante que hora é string HH:MM:SS
        h_str = str(hora_inicio).split(' ')[-1] # Remove "0 days" se houver
        
        dt_plantao = pd.to_datetime(f"{d_str} {h_str}")
        agora = datetime.now()
        
        diff = dt_plantao - agora
        horas = diff.total_seconds() / 3600
        
        # Se já passou ou é muito em cima
        if horas < 12: return False, horas
        return True, horas
    except Exception as e:
        print(f"Erro data: {e}")
        # Se der erro na conversão, bloqueia por segurança
        return False, 0

def get_sugestoes_ia_com_regras(id_plantao_vago, ignorar_antecedencia=False):
    engine = DatabaseConnection.get_engine()
    
    df_plantao = pd.read_sql("SELECT * FROM plantoes WHERE id = %s", engine, params=(id_plantao_vago,))
    if df_plantao.empty: return pd.DataFrame()
    plantao = df_plantao.iloc[0]
    
    # Calcula duração do plantão alvo (corrigindo noturno)
    ti = pd.to_timedelta(str(plantao['hora_inicio']))
    tf = pd.to_timedelta(str(plantao['hora_fim']))
    if tf < ti: tf += timedelta(days=1)
    duracao_plantao = (tf - ti).total_seconds() / 3600

    # --- REGRA 3: ANTECEDÊNCIA ---
    ok_antec, h_restantes = check_antecedencia(plantao['data'], plantao['hora_inicio'])
    
    if not ok_antec and not ignorar_antecedencia:
        msg_erro = "Plantão já ocorreu/passou." if h_restantes < 0 else f"Antecedência crítica: {h_restantes:.1f}h (Mínimo 12h)."
        return pd.DataFrame([{
            'error': 'antecedencia', 
            'msg': f"⛔ BLOQUEIO REGRA 3: {msg_erro}",
            'horas_restantes': h_restantes
        }])

    # IA Suggestion
    candidatos_ia = ai_service.recomendar_substitutos(
        plantao['id_funcao'], plantao['id_local'], plantao['data'], plantao['hora_inicio']
    )
    if candidatos_ia.empty: return pd.DataFrame()

    candidatos_validos = []
    LIMIT_HORAS = 40.0 # Regra de negócio fixa (já que não tem no banco)

    for _, cand in candidatos_ia.iterrows():
        # Regra 2
        if check_conflito_horario(cand['id'], plantao['data'], plantao['hora_inicio'], plantao['hora_fim']):
            continue 
        
        carga_atual = calcular_horas_semana(cand['id'], plantao['data'])
        nova_carga = carga_atual + duracao_plantao
        
        # Regra 1
        if nova_carga > LIMIT_HORAS:
            continue
            
        cand['carga_atual'] = carga_atual
        cand['carga_projetada'] = nova_carga
        cand['limite_horas'] = LIMIT_HORAS
        candidatos_validos.append(cand)
            
    df_final = pd.DataFrame(candidatos_validos)
    
    if not df_final.empty:
        # Regra 4: Ordena por quem está mais "livre" (Menor Carga -> Maior Score IA)
        df_final = df_final.sort_values(by=['carga_atual', 'match_score'], ascending=[True, False])
        return df_final.head(3)
        
    return pd.DataFrame()