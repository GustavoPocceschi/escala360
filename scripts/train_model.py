import sys
import os
import torch
import torch.nn as nn
import torch.optim as optim
import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import MinMaxScaler

# Adiciona o diretório raiz ao path para conseguir importar o src
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.database import DatabaseConnection

# ==========================================
# 1. CONFIGURAÇÕES E HIPERPARÂMETROS
# ==========================================
MODEL_PATH = os.path.join('src', 'models', 'recommender.pth')
NUM_EPOCHS = 50
BATCH_SIZE = 32
LEARNING_RATE = 0.001

# Garantir que a pasta models existe
os.makedirs(os.path.dirname(MODEL_PATH), exist_ok=True)

# ==========================================
# 2. ARQUITETURA DA REDE NEURAL (PYTORCH)
# ==========================================
class RecommenderNet(nn.Module):
    def __init__(self, num_profs, num_funcoes, num_locais, embedding_dim=16):
        super(RecommenderNet, self).__init__()
        
        # Embeddings: Transformam IDs (inteiros) em vetores densos de características
        # Isso permite que a rede aprenda "semelhanças" entre profissionais
        self.prof_embedding = nn.Embedding(num_profs + 1, embedding_dim)
        self.funcao_embedding = nn.Embedding(num_funcoes + 1, embedding_dim)
        self.local_embedding = nn.Embedding(num_locais + 1, embedding_dim)
        self.dia_embedding = nn.Embedding(8, 4)   # 7 dias da semana
        self.turno_embedding = nn.Embedding(4, 4) # 3 turnos (manhã, tarde, noite)

        # Camadas Densas (MLP)
        # Entrada: soma das dimensões dos embeddings
        input_dim = (embedding_dim * 3) + 4 + 4 
        
        self.fc1 = nn.Linear(input_dim, 128)
        self.dropout1 = nn.Dropout(0.2)
        self.fc2 = nn.Linear(128, 64)
        self.fc3 = nn.Linear(64, 1) # Saída única: Score (0 a 1)

    def forward(self, prof_id, funcao_id, local_id, dia, turno):
        # Passa pelos embeddings
        emb_prof = self.prof_embedding(prof_id)
        emb_funcao = self.funcao_embedding(funcao_id)
        emb_local = self.local_embedding(local_id)
        emb_dia = self.dia_embedding(dia)
        emb_turno = self.turno_embedding(turno)

        # Concatena todos os vetores
        x = torch.cat([emb_prof, emb_funcao, emb_local, emb_dia, emb_turno], dim=1)

        # Passa pelas camadas densas
        x = torch.relu(self.fc1(x))
        x = self.dropout1(x)
        x = torch.relu(self.fc2(x))
        x = torch.sigmoid(self.fc3(x)) # Sigmoid garante saída entre 0 e 1
        
        return x

# ==========================================
# 3. GERAÇÃO DE DADOS SINTÉTICOS (ENGENHARIA DE FEATURES)
# ==========================================
def generate_training_data():
    print("📊 Gerando dataset de treino sintético...")
    
    engine = DatabaseConnection.get_engine()
    
    # Buscamos IDs reais do banco para consistência
    profs = pd.read_sql("SELECT id, cargo FROM profissionais", engine)
    plantoes = pd.read_sql("SELECT id, id_funcao, id_local, data, hora_inicio FROM plantoes", engine)
    
    data = []
    
    # Vamos simular 2000 interações de treino
    for _ in range(2000):
        # Seleciona um plantão aleatório
        plantao = plantoes.sample(1).iloc[0]
        # Seleciona um profissional aleatório
        prof = profs.sample(1).iloc[0]
        
        # Feature Engineering: Extrair Dia da Semana e Turno
        dt = pd.to_datetime(plantao['data'])
        dia_semana = dt.dayofweek # 0=Segunda, 6=Domingo
        
        hora = (pd.to_timedelta(str(plantao['hora_inicio'])).seconds // 3600)
        if 5 <= hora < 13: turno = 0   # Manhã
        elif 13 <= hora < 19: turno = 1 # Tarde
        else: turno = 2                # Noite

        # --- LÓGICA DO "ORÁCULO" (SIMULADOR DE PREFERÊNCIA) ---
        # Aqui criamos padrões para a IA descobrir.
        # Sem isso, a IA aprenderia apenas ruído aleatório.
        score = 0.5 # Base neutra
        
        # Regra 1: Médicos preferem UTI (local 1), Enfermeiros preferem PS (local 2)
        if prof['cargo'] == 'Médico' and plantao['id_local'] == 1: score += 0.3
        if prof['cargo'] == 'Enfermeira' and plantao['id_local'] == 2: score += 0.2
        
        # Regra 2: Profissionais com ID par preferem manhã, ímpar preferem noite
        if (prof['id'] % 2 == 0) and turno == 0: score += 0.2
        if (prof['id'] % 2 != 0) and turno == 2: score += 0.2
        
        # Regra 3: Ninguém gosta de domingo (dia 6)
        if dia_semana == 6: score -= 0.1

        # Adiciona um ruído aleatório para não ficar perfeito (+- 0.1)
        noise = np.random.normal(0, 0.1)
        final_score = np.clip(score + noise, 0.0, 1.0)

        data.append({
            'id_profissional': prof['id'],
            'id_funcao': plantao['id_funcao'],
            'id_local': plantao['id_local'],
            'dia_semana': dia_semana,
            'turno': turno,
            'score': final_score
        })
    
    return pd.DataFrame(data)

# ==========================================
# 4. LOOP DE TREINAMENTO
# ==========================================
def train():
    # 1. Preparar Dados
    df = generate_training_data()
    
    # Definir máximos para configurar tamanho dos Embeddings
    max_prof = df['id_profissional'].max()
    max_func = df['id_funcao'].max()
    max_local = df['id_local'].max()

    # Separar X e y
    X = df[['id_profissional', 'id_funcao', 'id_local', 'dia_semana', 'turno']].values
    y = df['score'].values

    # Split Treino/Teste
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

    # Converter para Tensores PyTorch
    X_train_tensor = torch.tensor(X_train, dtype=torch.long)
    y_train_tensor = torch.tensor(y_train, dtype=torch.float32).view(-1, 1)
    
    # 2. Instanciar Modelo
    model = RecommenderNet(max_prof, max_func, max_local)
    criterion = nn.MSELoss() # Mean Squared Error para regressão (0 a 1)
    optimizer = optim.Adam(model.parameters(), lr=LEARNING_RATE)

    print(f"🧠 Iniciando treinamento por {NUM_EPOCHS} épocas...")
    model.train()
    
    for epoch in range(NUM_EPOCHS):
        optimizer.zero_grad()
        outputs = model(
            X_train_tensor[:, 0], # prof
            X_train_tensor[:, 1], # funcao
            X_train_tensor[:, 2], # local
            X_train_tensor[:, 3], # dia
            X_train_tensor[:, 4]  # turno
        )
        loss = criterion(outputs, y_train_tensor)
        loss.backward()
        optimizer.step()
        
        if (epoch+1) % 10 == 0:
            print(f"   Época [{epoch+1}/{NUM_EPOCHS}], Loss: {loss.item():.4f}")

    # 3. Salvar Modelo e Metadados
    print("💾 Salvando modelo treinado...")
    torch.save({
        'model_state_dict': model.state_dict(),
        'metadata': {
            'max_prof': max_prof,
            'max_func': max_func,
            'max_local': max_local
        }
    }, MODEL_PATH)
    print(f"✅ Modelo salvo em: {MODEL_PATH}")

if __name__ == "__main__":
    train()