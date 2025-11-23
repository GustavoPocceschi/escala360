# **🏥 Escala360 \- Sistema Inteligente de Gestão de Escalas**

**Versão:** 1.3 | **Status:** Produção Acadêmica

## **1\. Resumo Executivo**

O setor de saúde enfrenta desafios críticos na gestão de recursos humanos, especialmente no que tange à alocação eficiente de plantonistas e à mitigação de absenteísmo. O projeto **Escala360** surge como uma resposta tecnológica a essa demanda, propondo um sistema **Full Stack** integrado a um modelo de **Inteligência Artificial**. Diferente de planilhas estáticas, a solução utiliza Deep Learning para recomendar substitutos ideais baseados em histórico de afinidade, respeitando rigorosamente as leis trabalhistas (CLT) e regras de negócio hospitalares.

## **2\. Metodologia e Tecnologias**

O desenvolvimento seguiu uma abordagem híbrida, unindo a metodologia **CRISP-DM** (padrão para mineração de dados) com práticas modernas de Engenharia de Software.

### **2.1 Stack Tecnológico**

* **Linguagem:** Python 3.10+  
* **Frontend:** Streamlit (Framework de Data Apps)  
* **Backend:** Controladores Python puros  
* **Banco de Dados:** MySQL 8.0 (via SQLAlchemy ORM)  
* **Inteligência Artificial:** PyTorch (Redes Neurais)  
* **Manipulação de Dados:** Pandas & NumPy

## **3\. Arquitetura do Sistema**

O sistema opera em uma arquitetura de três camadas (MVC Simplificado), garantindo a separação entre a interface do usuário, as regras de negócio e a persistência de dados.

### **3.1 Camada de Dados (Model)**

O banco de dados foi modelado em **Star Schema** adaptado para operações transacionais.

* **profissionais**: Entidade mestre contendo médicos, enfermeiros e técnicos.  
* **plantoes**: Tabela de fatos contendo a grade horária e local (UTI, PS).  
* **escalas**: Tabela associativa que liga profissional a plantão.  
* **substituicoes**: Histórico de trocas realizadas (log de eventos).

### **3.2 Camada de Inteligência (AI Engine)**

O "cérebro" do sistema é uma Rede Neural Feedforward desenvolvida em PyTorch.

* **Input:** ID do Profissional, ID da Função, Dia da Semana, Turno (Manhã/Tarde/Noite).  
* **Camada de Embeddings:** Transforma IDs categóricos em vetores densos, permitindo que a IA aprenda "afinidades" ocultas (ex: Dr. João prefere plantões noturnos na UTI).  
* **Output:** Um score de 0 a 1 indicando a probabilidade de sucesso da alocação.

### **3.3 Camada de Controle (Controllers)**

Localizada em src/controllers/scale\_controller.py, esta camada atua como o "juiz" das decisões, implementando travas de segurança:

* **check\_conflito\_horario()**: Garante que um profissional não seja alocado em dois locais simultaneamente.  
* **check\_carga\_horaria()**: Monitora o limite de 40h semanais. Se a substituição sugerida violar esse teto, o candidato é descartado automaticamente, mesmo que tenha alto score na IA.

## **4\. Funcionalidades Detalhadas**

### **📊 4.1 Dashboard Gerencial**

Painel de Business Intelligence (BI) para visão macro.

* **Filtros Temporais:** Permite alternar a visão entre *Diário*, *Semanal* e *Mensal*.  
* **KPI de Efetividade:** Fórmula: (Total Escalas \- Substituições) / Total Escalas. Mede a estabilidade da equipe.  
* **Monitor de Burnout:** Gráfico que rankeia os 10 profissionais com maior carga horária acumulada, permitindo intervenção preventiva do RH.

### **📅 4.2 Calendário Integrado**

Interface operacional para gestão dia-a-dia.

* **Destaque Visual:** Escalas que sofreram alteração (substituição) são destacadas em amarelo.  
* **Fluxo de Troca:** Botão "🔄 Trocar" integrado a cada linha da tabela. Ao clicar, o sistema carrega o contexto daquele plantão específico sem sair da tela.

### **🤖 4.3 Motor de Recomendação (IA)**

Funcionalidade core do projeto. Ao solicitar uma substituição:

1. O sistema identifica o plantão vago.  
2. A IA gera um ranking de afinidade para todos os profissionais ativos.  
3. O Controller filtra este ranking, removendo candidatos com conflito de horário ou carga estourada.  
4. O Frontend exibe os **Top 3 Candidatos** válidos com seus respectivos *Match Scores*.

### **📝 4.4 Auditoria**

Módulo de Compliance e Segurança.

* Registra imutavelmente: *Quem* fez a troca, *Quando* foi feita e *Qual* foi a alteração.  
* Garante rastreabilidade total das operações para fins administrativos.

## **5\. Dicionário de Dados (Principais Tabelas)**

| Tabela | Coluna | Descrição |
| :---- | :---- | :---- |
| **profissionais** | ativo | Flag booleano (0/1) para Soft Delete. Profissionais inativos não aparecem na IA. |
| **plantoes** | id\_funcao | 1: Médico, 2: Enfermeiro, 3: Técnico. Define o pool de substitutos. |
| **escalas** | status | 'ativo' ou 'cancelado'. Permite histórico de alocações sem perder dados. |
| **auditoria** | acao | Tipos: 'criado', 'troca\_ia', 'aprovado'. Mapeia a origem da mudança. |

