import torch
import torch.nn as nn
import pandas as pd
import os
import sys
from pathlib import Path

# Ajuste de path para importação
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
from src.database import DatabaseConnection

# Caminho do modelo treinado
MODEL_PATH = os.path.join('src', 'models', 'recommender.pth')

# ==========================================
# 1. REPLICAÇÃO DA ARQUITETURA
# ==========================================
class RecommenderNet(nn.Module):
    def __init__(self, num_profs, num_funcoes, num_locais, embedding_dim=16):
        super(RecommenderNet, self).__init__()
        self.prof_embedding = nn.Embedding(num_profs + 1, embedding_dim)
        self.funcao_embedding = nn.Embedding(num_funcoes + 1, embedding_dim)
        self.local_embedding = nn.Embedding(num_locais + 1, embedding_dim)
        self.dia_embedding = nn.Embedding(8, 4)
        self.turno_embedding = nn.Embedding(4, 4)

        input_dim = (embedding_dim * 3) + 4 + 4 
        
        self.fc1 = nn.Linear(input_dim, 128)
        self.dropout1 = nn.Dropout(0.2)
        self.fc2 = nn.Linear(128, 64)
        self.fc3 = nn.Linear(64, 1)

    def forward(self, prof_id, funcao_id, local_id, dia, turno):
        emb_prof = self.prof_embedding(prof_id)
        emb_funcao = self.funcao_embedding(funcao_id)
        emb_local = self.local_embedding(local_id)
        emb_dia = self.dia_embedding(dia)
        emb_turno = self.turno_embedding(turno)

        x = torch.cat([emb_prof, emb_funcao, emb_local, emb_dia, emb_turno], dim=1)
        x = torch.relu(self.fc1(x))
        x = torch.relu(self.fc2(x))
        x = torch.sigmoid(self.fc3(x))
        return x

# ==========================================
# 2. CLASSE DE PREVISÃO (CORRIGIDA)
# ==========================================
class AIService:
    def __init__(self):
        self.model = None
        self.metadata = None
        self.load_model()

    def load_model(self):
        if not os.path.exists(MODEL_PATH):
            print("⚠️ Modelo não encontrado. Treine primeiro!")
            return

        try:
            checkpoint = torch.load(MODEL_PATH)
            self.metadata = checkpoint['metadata']
            
            self.model = RecommenderNet(
                self.metadata['max_prof'],
                self.metadata['max_func'],
                self.metadata['max_local']
            )
            
            self.model.load_state_dict(checkpoint['model_state_dict'])
            self.model.eval()
            print("✅ Modelo IA carregado na memória.")
        except Exception as e:
            print(f"❌ Erro ao carregar modelo: {e}")

    def recomendar_substitutos(self, id_funcao, id_local, data_plantao, hora_inicio):
        """
        Retorna lista de profissionais ordenados pelo Score de compatibilidade
        """
        if not self.model: return pd.DataFrame() # Retorna DF vazio se sem modelo

        engine = DatabaseConnection.get_engine()
        
        query_profs = """
            SELECT id, nome, cargo 
            FROM profissionais 
            WHERE ativo = 1
        """
        df_profs = pd.read_sql(query_profs, engine)
        
        # --- FEATURE ENGINEERING ---
        dt = pd.to_datetime(data_plantao)
        dia_semana = dt.dayofweek
        
        # === CORREÇÃO CRÍTICA AQUI ===
        # Tratamento robusto para extrair a hora, ignorando "0 days" se existir
        try:
            hora_str = str(hora_inicio)
            if "days" in hora_str:
                # Transforma "0 days 19:00:00" em "19:00:00"
                hora_limpa = hora_str.split(' ')[-1]
                hora = int(hora_limpa.split(':')[0])
            else:
                # Caso venha "19:00:00" direto
                hora = int(hora_str.split(':')[0])
        except:
            # Fallback de segurança: assume turno da manhã (8h) se falhar
            hora = 8 
        
        # Definição do Turno
        if 5 <= hora < 13: turno = 0
        elif 13 <= hora < 19: turno = 1
        else: turno = 2

        resultados = []

        with torch.no_grad():
            for _, prof in df_profs.iterrows():
                # Proteção contra IDs novos que a IA nunca viu
                if prof['id'] > self.metadata['max_prof']: continue

                t_prof = torch.tensor([prof['id']])
                t_func = torch.tensor([id_funcao])
                t_local = torch.tensor([id_local])
                t_dia = torch.tensor([dia_semana])
                t_turno = torch.tensor([turno])

                score = self.model(t_prof, t_func, t_local, t_dia, t_turno).item()
                
                resultados.append({
                    'id': prof['id'],
                    'nome': prof['nome'],
                    'cargo': prof['cargo'],
                    'match_score': score * 100
                })

        df_result = pd.DataFrame(resultados)
        if not df_result.empty:
            df_result = df_result.sort_values(by='match_score', ascending=False)
        
        return df_result