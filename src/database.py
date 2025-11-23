import os
from pathlib import Path  # Importação necessária para corrigir o caminho
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError

# CORREÇÃO: Define o caminho explícito para o arquivo .env
# Pega o caminho deste arquivo (database.py), sobe um nível (para raiz) e procura o .env
env_path = Path(__file__).resolve().parent.parent / '.env'
load_dotenv(dotenv_path=env_path)

class DatabaseConnection:
    """
    Classe Singleton para gerenciar a conexão com o banco de dados MySQL via SQLAlchemy.
    """
    _engine = None

    @classmethod
    def get_engine(cls):
        """
        Cria ou retorna a engine de conexão existente (Singleton).
        """
        if cls._engine is None:
            try:
                # Recupera credenciais das variáveis de ambiente
                host = os.getenv('DB_HOST')
                user = os.getenv('DB_USER')
                password = os.getenv('DB_PASSWORD')
                database = os.getenv('DB_NAME')

                # Debug: Imprime o que encontrou (ajuda a ver se leu o arquivo)
                # Remova esses prints em produção por segurança
                print(f"🔍 Debug - Lendo .env em: {env_path}")
                print(f"   Host: {host}, User: {user}, Database: {database}")

                if not all([host, user, database]):
                    raise ValueError("Variáveis de ambiente de banco de dados não configuradas corretamente.")

                # Cria a URL de conexão do SQLAlchemy
                connection_string = f"mysql+mysqlconnector://{user}:{password}@{host}/{database}"

                print("🔌 Tentando estabelecer conexão com o pool do SQLAlchemy...")
                
                cls._engine = create_engine(
                    connection_string,
                    pool_size=5,
                    max_overflow=10,
                    pool_recycle=3600
                )
            except Exception as e:
                print(f"❌ Erro fatal ao criar engine: {e}")
                raise e
        
        return cls._engine

    @staticmethod
    def test_connection():
        """
        Testa se a conexão está ativa executando uma query simples.
        """
        try:
            engine = DatabaseConnection.get_engine()
            with engine.connect() as connection:
                result = connection.execute(text("SELECT 1"))
                row = result.fetchone()
                
                if row and row[0] == 1:
                    print("✅ Conexão com MySQL ativa e operante!")
                    return True
                else:
                    print("⚠️ Conexão estabelecida, mas retorno inesperado.")
                    return False
                    
        except SQLAlchemyError as e:
            print(f"❌ Falha no teste de conexão: {e}")
            return False

if __name__ == "__main__":
    DatabaseConnection.test_connection()