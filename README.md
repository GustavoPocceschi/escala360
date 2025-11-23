# **🏥 Escala360 \- Sistema de Gestão de Escalas com IA**

**Projeto Acadêmico de Data Science e Engenharia de Software** \> Um sistema Full Stack para gestão hospitalar que utiliza Deep Learning para resolver o problema de absenteísmo em escalas de plantão.

## **🎯 Sobre o Projeto**

O **Escala360** é uma solução desenvolvida para otimizar a alocação de profissionais de saúde e gerenciar substituições de plantões de forma inteligente.

Diferente de planilhas estáticas, o sistema possui um **Motor de Recomendação** baseado em Redes Neurais (PyTorch) que analisa o histórico e perfil dos profissionais para sugerir o substituto ideal, respeitando automaticamente regras de negócio críticas (como limite de 40h semanais e conflitos de horário).

### **🚀 Principais Funcionalidades**

* **📊 Dashboard Gerencial:** KPIs de efetividade, gráficos de tendência de absenteísmo e monitor de risco de *burnout* da equipe.  
* **📅 Calendário Integrado:** Visualização interativa das escalas com destaque visual para plantões que sofreram alteração.  
* **🤖 IA de Recomendação:** Algoritmo de Deep Learning (Embeddings) que ranqueia os melhores substitutos por afinidade (Score de Match).  
* **🛡️ Regras de Controle (Backend):** Validação automática de carga horária (CLT) e conflitos de agenda antes de efetivar qualquer troca.  
* **📝 Auditoria Imutável:** Rastreabilidade total de quem realizou alterações na escala.

## **🛠️ Tecnologias Utilizadas**

* **Linguagem:** Python 3.10  
* **Frontend:** Streamlit (Framework de Data Apps)  
* **Banco de Dados:** MySQL 8.0  
* **ORM:** SQLAlchemy  
* **Machine Learning:** PyTorch (Redes Neurais), Scikit-Learn  
* **Data Engineering:** Pandas, NumPy, Faker (Dados Sintéticos)

## **📸 Screenshots**

*\!\[Tela do Dashboard 1\](docs/img/dashboard1.png)*

*\!\[Tela do Dashboard 2\](docs/img/dashboard2.png)*

*\!\[Tela do Calendário 1\](docs/img/calendar1.png)*

*\!\[Tela do Calendário 2\](docs/img/calendar2.png)*

## **⚙️ Como Rodar o Projeto Localmente**

Siga os passos abaixo para configurar o ambiente de desenvolvimento.

### **Pré-requisitos**

* Python 3.10+  
* MySQL Server instalado e rodando

### **1\. Clonar o Repositório**

git clone \[https://github.com/GustavoPocceschi/escala360.git\](https://github.com/GustavoPocceschi/escala360.git)  
cd escala360

### **2\. Configurar Ambiente Virtual**

Recomendado para isolar as dependências.

\# Windows  
py \-3.10 \-m venv .venv  
.venv\\Scripts\\activate

\# Linux/Mac  
python3.10 \-m venv .venv  
source .venv/bin/activate

### **3\. Instalar Dependências**

pip install \-r requirements.txt

### **4\. Configurar Banco de Dados**

1. Crie um banco de dados vazio no MySQL chamado escala360.  
2. Crie um arquivo .env na raiz do projeto e configure suas credenciais:  
   DB\_HOST=localhost  
   DB\_USER=root  
   DB\_PASSWORD=sua\_senha\_mysql  
   DB\_NAME=escala360

3. Execute os scripts SQL da pasta sql/ na ordem numérica para criar a estrutura das tabelas.

### **5\. Popular com Dados Fictícios**

Execute o script gerador de dados para criar profissionais, plantões e histórico para a IA:

python scripts/populate\_db.py

### **6\. Treinar a Inteligência Artificial**

Gere o modelo preditivo (.pth) baseado nos dados populados:

python scripts/train\_model.py

### **7\. Executar a Aplicação**

streamlit run src/app.py

O sistema abrirá automaticamente no seu navegador em http://localhost:8501.

## **📂 Estrutura do Projeto**

Escala360/  
├── .env                  \# Variáveis de ambiente (Senhas)  
├── docs/                 \# Documentação técnica  
├── notebooks/            \# Jupyter Notebooks para análise exploratória  
├── scripts/              \# Scripts de automação (ETL, Treino IA)  
├── sql/                  \# Scripts SQL (Schema, Views)  
├── src/                  \# Código Fonte da Aplicação  
│   ├── controllers/      \# Regras de Negócio  
│   ├── models/           \# Motor de Inferência da IA  
│   ├── app.py            \# Frontend (Streamlit)  
│   └── database.py       \# Conexão com Banco  
└── requirements.txt      \# Lista de dependências

## **📄 Licença**

Este projeto foi desenvolvido para fins acadêmicos. Sinta-se à vontade para utilizar como referência para estudos.

\<p align="center"\>  
Desenvolvido com 💙 por Gustavo Pocceschi  
\</p\>