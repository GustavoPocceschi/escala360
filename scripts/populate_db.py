import mysql.connector
from faker import Faker
import random
from datetime import datetime, timedelta, time

# Configuração da Conexão (ALTERE CONFORME SEU AMBIENTE)
DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',        # Seu usuário MySQL
    'password': '',        # Sua senha MySQL
    'database': 'escala360'
}

# Inicializando Faker com localização Brasil
fake = Faker('pt_BR')

def create_connection():
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        return conn
    except mysql.connector.Error as err:
        print(f"Erro ao conectar: {err}")
        return None

def populate():
    conn = create_connection()
    if not conn: return
    cursor = conn.cursor()

    print("🚀 Iniciando população do banco de dados Escala360...")

    # ---------------------------------------------------------
    # 1. Gerar Profissionais (Meta: > 50)
    # ---------------------------------------------------------
    cargos = ['Médico', 'Enfermeiro', 'Técnico de Enfermagem']
    profissionais_ids = []
    
    print("👤 Gerando Profissionais...")
    sql_prof = "INSERT INTO profissionais (nome, cargo, email, telefone, ativo) VALUES (%s, %s, %s, %s, %s)"
    
    for _ in range(60): # Gerando 60 profissionais
        nome = fake.name()
        cargo = random.choice(cargos)
        # Criando email coerente com o nome
        email = f"{nome.lower().replace(' ', '.')}@hospital.com.br" 
        telefone = fake.cellphone_number()
        ativo = True
        
        cursor.execute(sql_prof, (nome, cargo, email, telefone, ativo))
    
    conn.commit()
    
    # Recuperar IDs gerados
    cursor.execute("SELECT id FROM profissionais")
    profissionais_ids = [row[0] for row in cursor.fetchall()]

    # ---------------------------------------------------------
    # 2. Gerar Plantões e Escalas (Histórico e Futuro)
    # ---------------------------------------------------------
    # Definição de datas: Hoje - 90 dias até Hoje + 30 dias
    data_hoje = datetime.now().date()
    data_inicio = data_hoje - timedelta(days=90)
    data_fim = data_hoje + timedelta(days=30)
    
    delta_dias = (data_fim - data_inicio).days
    
    turnos = [
        (time(7, 0), time(13, 0)),  # Manhã
        (time(13, 0), time(19, 0)), # Tarde
        (time(19, 0), time(7, 0))   # Noite
    ]

    sql_plantao = "INSERT INTO plantoes (data, hora_inicio, hora_fim, id_funcao, id_local) VALUES (%s, %s, %s, %s, %s)"
    sql_escala = "INSERT INTO escalas (id_plantao, id_profissional, status) VALUES (%s, %s, %s)"
    
    print(f"📅 Gerando Plantões e Escalas entre {data_inicio} e {data_fim}...")
    
    escalas_criadas = [] # Para uso nas substituições

    for i in range(delta_dias + 1):
        data_atual = data_inicio + timedelta(days=i)
        
        # Para cada dia, geramos 3 turnos em 2 locais diferentes = 6 plantões/dia
        for id_local in [1, 2]: 
            for horario in turnos:
                # Inserir Plantão
                # id_funcao simulado (1 a 3)
                id_funcao = random.randint(1, 3) 
                cursor.execute(sql_plantao, (data_atual, horario[0], horario[1], id_funcao, id_local))
                id_plantao = cursor.lastrowid

                # Inserir Escala (Alocar profissional)
                # Em um sistema real, validariamos se o cargo bate com a funcao.
                # Aqui faremos aleatório para simplificar o script acadêmico.
                id_prof = random.choice(profissionais_ids)
                cursor.execute(sql_escala, (id_plantao, id_prof, 'ativo'))
                id_escala = cursor.lastrowid
                
                escalas_criadas.append({
                    'id': id_escala, 
                    'id_prof': id_prof,
                    'data': data_atual
                })

    conn.commit()

    # ---------------------------------------------------------
    # 3. Gerar Substituições e Auditoria
    # ---------------------------------------------------------
    print("🔄 Gerando Substituições e Auditoria...")
    
    sql_sub = """INSERT INTO substituicoes 
                (id_escala_original, id_profissional_solicitante, id_profissional_substituto, status, data_solicitacao) 
                VALUES (%s, %s, %s, %s, %s)"""
    
    # Gerar substituições para 10% das escalas
    num_subs = int(len(escalas_criadas) * 0.10)
    amostra_substituicoes = random.sample(escalas_criadas, num_subs)

    for escala in amostra_substituicoes:
        solicitante = escala['id_prof']
        # Substituto deve ser alguém diferente do solicitante
        substituto = random.choice([p for p in profissionais_ids if p != solicitante])
        status = random.choice(['pendente', 'aprovado', 'recusado'])
        
        # Data da solicitação um pouco antes da data do plantão
        data_solic = datetime.combine(escala['data'], time(8,0)) - timedelta(days=random.randint(1, 5))

        cursor.execute(sql_sub, (escala['id'], solicitante, substituto, status, data_solic))
        
        # Gerar registro de auditoria simples
        cursor.execute("INSERT INTO auditoria (entidade, id_entidade, acao, usuario) VALUES (%s, %s, %s, %s)",
                       ('substituicao', cursor.lastrowid, 'criado', 'sistema_bot'))

    conn.commit()
    
    print("✅ População concluída com sucesso!")
    print(f"   - Profissionais gerados: 60")
    print(f"   - Plantões/Escalas gerados: aprox {delta_dias * 6}")
    print(f"   - Substituições geradas: {num_subs}")

    cursor.close()
    conn.close()

if __name__ == "__main__":
    populate()