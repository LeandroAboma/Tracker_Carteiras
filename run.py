import multiprocessing
import asyncio
import os
import sys
import logging
from dotenv import load_dotenv
from web3 import Web3
# Garante que estamos importando o nome correto
from analyst_bot import AsyncTransactionAnalyser
from constants import NETWORK_METADATA

# Configuração básica de logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger("MainOrchestrator")

def load_networks_from_env() -> dict:
    load_dotenv()
    configured_networks = {}
    logger.info("Carregando configurações de rede do arquivo .env...")
    
    for key, value in os.environ.items():
        if key.endswith("_URL") and "http" in value:
            network_name = key.replace("_URL", "")
            if network_name in NETWORK_METADATA:
                logger.info(f"> Rede encontrada: {network_name}")
                config = NETWORK_METADATA[network_name].copy()
                config["RPC_URL"] = value
                configured_networks[network_name] = config
                
    return configured_networks

def load_wallets_globally() -> list:
    logger.info("Carregando carteiras do arquivo wallets.txt...")
    try:
        with open('wallets.txt', 'r') as f:
            wallets = [line.strip() for line in f if line.strip() and not line.startswith('#')]
            checksummed_wallets = [Web3.to_checksum_address(w) for w in wallets]
            logger.info(f"> {len(checksummed_wallets)} carteira(s) carregada(s).")
            return checksummed_wallets
    except FileNotFoundError:
        logger.critical("ERRO FATAL: Arquivo 'wallets.txt' não encontrado.")
        return []
    except Exception as e:
        logger.critical(f"ERRO FATAL ao carregar carteiras: {e}")
        return []

def start_bot_instance(network_name: str, network_config: dict, wallets: list):
    """Função alvo para cada processo, inicia uma instância do bot."""
    # Reconfigura logging para o processo filho
    logging.basicConfig(
        level=logging.INFO,
        format=f'%(asctime)s - [{network_name}] - %(levelname)s - %(message)s'
    )
    
    logger.info(f"Iniciando processo de análise para a rede: {network_name.upper()}")
    try:
        # Garante que estamos criando uma instância da classe correta
        bot = AsyncTransactionAnalyser(network_name, network_config, wallets)
        asyncio.run(bot.run())
    except KeyboardInterrupt:
        logger.info(f"Processo de análise para {network_name} encerrado.")
    except Exception as e:
        import traceback
        logger.critical(f"!!!!!!!!!!!!!!! PROCESSO DE ANÁLISE {network_name} MORREU INESPERADAMENTE !!!!!!!!!!!!!!!")
        logger.critical(f"ERRO: {e}")
        traceback.print_exc()

def main():
    print("="*60)
    print("   Iniciando Orquestrador do Bot (Modo Polling)   ")
    print("="*60)
    
    active_networks = load_networks_from_env()
    wallets = load_wallets_globally()
    
    if not active_networks or not wallets:
        logger.error("Nenhuma rede HTTP ou carteira configurada. Encerrando.")
        return
        
    processes = []
    for network_name, network_config in active_networks.items():
        process = multiprocessing.Process(
            target=start_bot_instance,
            args=(network_name, network_config, wallets)
        )
        processes.append(process)
        process.start()
        
    try:
        for process in processes:
            process.join()
    except KeyboardInterrupt:
        print("\nSinal de interrupção recebido... Encerrando todos os processos.")
        for process in processes:
            process.terminate()
        print("Todos os processos foram encerrados.")

if __name__ == "__main__":
    if sys.platform.startswith('win'):
        multiprocessing.freeze_support()
    main()