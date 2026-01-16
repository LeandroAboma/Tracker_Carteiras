import asyncio
import logging
import traceback
from web3 import Web3
from multicall import Call, Multicall
from constants import EVENT_HEX, POOL_ABI, ERC_GENERIC_ABI, ZERO_ADDRESS
from discord_webhook import send_discord_notification

# Configuração de logging
logger = logging.getLogger(__name__)

TOKEN_INFO_CACHE = {}

# Garante que o nome da classe corresponde ao que o run.py importa
class AsyncTransactionAnalyser:
    def __init__(self, network_name: str, network_config: dict, wallets_to_track: list):
        self.blockchain_name = network_name
        self.config = network_config
        self.w3 = Web3(Web3.HTTPProvider(self.config["RPC_URL"], request_kwargs={'timeout': 60}))
        self.wallets_to_track = wallets_to_track
        logger.info(f"[{self.blockchain_name}] Bot iniciado. Monitorando {len(self.wallets_to_track)} carteira(s).")
        logger.debug(f"[{self.blockchain_name}] Carteiras: {self.wallets_to_track}")

    async def get_token_info(self, token_address: str):
        if token_address in TOKEN_INFO_CACHE:
            return TOKEN_INFO_CACHE[token_address]
        
        try:
            calls = [
                Call(token_address, ['symbol()(string)'], [['symbol', None]]),
                Call(token_address, ['name()(string)'], [['name', None]]),
                Call(token_address, ['decimals()(uint8)'], [['decimals', None]])
            ]
            token_data = await Multicall(calls, _w3=self.w3).coroutine()
            TOKEN_INFO_CACHE[token_address] = token_data
            return token_data
        except Exception as e:
            logger.debug(f"[{self.blockchain_name}] Falha ao obter info do token {token_address}: {e}")
            TOKEN_INFO_CACHE[token_address] = {}
            return {}

    def get_display_name(self, token_info, contract_address):
        if not token_info:
            return contract_address
        name = token_info.get('name')
        symbol = token_info.get('symbol')
        if name and symbol:
            return f"{name} ({symbol})"
        return name or symbol or contract_address

    async def analyze_transaction(self, tx, tx_receipt):
        maker_address = tx_receipt['from']
        tx_hash_hex = Web3.to_hex(tx.hash)
        
        payload = {
            "network": self.blockchain_name,
            "maker": maker_address,
            "tx_link": self.config['EXPLORER_URL'] + tx_hash_hex,
            "action_type": None,
            "description": ""
        }
        
        log_topics = {log.topics[0] for log in tx_receipt.logs if log.topics}

        # --- Hierarquia de Análise ---
        
        # 1. Swaps
        if EVENT_HEX["SWAP_V2"] in log_topics or EVENT_HEX["SWAP_V3"] in log_topics:
            payload['action_type'] = "SWAP"
            # Nota: A lógica detalhada de extração de swaps pode ser complexa e requer parsing de logs específicos.
            # Mantendo a estrutura atual simplificada para notificação.
            send_discord_notification(payload)
            return
        
        # 2. Wraps/Unwraps de WETH
        if tx.to and Web3.to_checksum_address(tx.to) == self.config.get("WETH_ADDRESS"):
             if EVENT_HEX["DEPOSIT_WETH"] in log_topics:
                amount = self.w3.from_wei(tx.value, 'ether')
                payload['action_type'] = "WRAP DE ETH"
                payload['description'] = f"Enrolou (wrap) **{amount:.4f} {self.config['NATIVE_SYMBOL']}** para WETH"
                send_discord_notification(payload)
                return
             elif EVENT_HEX["WITHDRAWAL_WETH"] in log_topics:
                # Tenta extrair o valor do log de Withdrawal
                try:
                    withdrawal_log = next(log for log in tx_receipt.logs if log.topics and log.topics[0] == EVENT_HEX["WITHDRAWAL_WETH"])
                    amount = self.w3.from_wei(int.from_bytes(withdrawal_log.data, 'big'), 'ether')
                except StopIteration:
                    amount = 0
                
                payload['action_type'] = "UNWRAP DE WETH"
                payload['description'] = f"Desenrolou (unwrap) **{amount:.4f} WETH** para {self.config['NATIVE_SYMBOL']}"
                send_discord_notification(payload)
                return
        
        # 3. Mints
        for log in tx_receipt.logs:
            if log.topics and log.topics[0] == EVENT_HEX["TRANSFER"]:
                # Transferência de 0x000...000 é Mint
                if Web3.to_checksum_address('0x' + log.topics[1].hex()[-40:]) == ZERO_ADDRESS:
                    to_addr = Web3.to_checksum_address('0x' + log.topics[2].hex()[-40:])
                    if to_addr in self.wallets_to_track:
                        is_nft = len(log.topics) == 4
                        token_info = await self.get_token_info(log.address)
                        display_name = self.get_display_name(token_info, log.address)
                        payload['action_type'] = "MINT"
                        
                        if is_nft:
                            token_id = int.from_bytes(log.topics[3], 'big')
                            payload['description'] = f"Mintou **1 NFT #{token_id}** da coleção `{display_name}`"
                        else:
                            decimals = token_info.get('decimals', 18)
                            amount = int.from_bytes(log.data, 'big') / 10**decimals
                            payload['description'] = f"Mintou **{amount:.4f} {display_name}**"
                        
                        send_discord_notification(payload)
                        return

        # 4. Transferências
        for log in tx_receipt.logs:
            if log.topics and log.topics[0] == EVENT_HEX["TRANSFER"]:
                from_addr = Web3.to_checksum_address('0x' + log.topics[1].hex()[-40:])
                to_addr = Web3.to_checksum_address('0x' + log.topics[2].hex()[-40:])
                
                if from_addr in self.wallets_to_track or to_addr in self.wallets_to_track:
                    is_nft = len(log.topics) == 4
                    token_info = await self.get_token_info(log.address)
                    display_name = self.get_display_name(token_info, log.address)
                    
                    if from_addr in self.wallets_to_track:
                        payload['action_type'] = "ENVIO DE NFT" if is_nft else "ENVIO DE TOKEN"
                        if is_nft:
                            token_id = int.from_bytes(log.topics[3], 'big')
                            payload['description'] = f"Enviou **1 NFT #{token_id}** ({display_name}) para `{to_addr}`"
                        else:
                            decimals = token_info.get('decimals', 18)
                            amount = int.from_bytes(log.data, 'big') / 10**decimals
                            payload['description'] = f"Enviou **{amount:.4f} {display_name}** para `{to_addr}`"
                    else:
                        payload['action_type'] = "RECEBIMENTO DE NFT" if is_nft else "RECEBIMENTO DE TOKEN"
                        if is_nft:
                            token_id = int.from_bytes(log.topics[3], 'big')
                            payload['description'] = f"Recebeu **1 NFT #{token_id}** ({display_name}) de `{from_addr}`"
                        else:
                            decimals = token_info.get('decimals', 18)
                            amount = int.from_bytes(log.data, 'big') / 10**decimals
                            payload['description'] = f"Recebeu **{amount:.4f} {display_name}** de `{from_addr}`"
                    
                    send_discord_notification(payload)
                    return

        # 5. Fallback Final
        payload['action_type'] = "INTERAÇÃO COM CONTRATO"
        payload['description'] = f"Carteira interagiu com o contrato `{tx.to}`"
        send_discord_notification(payload)


    async def process_block(self, block_num):
        try:
            block_data = await asyncio.to_thread(self.w3.eth.get_block, block_num, full_transactions=True)
            if not block_data or not block_data.transactions:
                return
            
            relevant_txs = [
                tx for tx in block_data.transactions 
                if (tx.get('from') in self.wallets_to_track or tx.get('to') in self.wallets_to_track)
            ]
            
            if not relevant_txs:
                return
            
            logger.info(f"[{self.blockchain_name}] Bloco {block_num}: {len(relevant_txs)} transações relevantes encontradas.")
            
            for tx in relevant_txs:
                try:
                    tx_receipt = await asyncio.to_thread(self.w3.eth.get_transaction_receipt, tx.hash)
                    if tx_receipt and tx_receipt.status == 1:
                        await self.analyze_transaction(tx, tx_receipt)
                except Exception as e:
                    logger.error(f"[{self.blockchain_name}] Erro ao analisar tx {tx.hash.hex()}: {e}")
                    traceback.print_exc()
        except Exception as e:
            logger.error(f"[{self.blockchain_name}] Erro crítico ao processar bloco {block_num}: {e}")

    async def run(self):
        if not self.w3.is_connected():
            logger.critical(f"[{self.blockchain_name}] ERRO: Não foi possível conectar ao RPC.")
            return
            
        try:
            last_block = await asyncio.to_thread(self.w3.eth.get_block_number)
        except Exception as e:
            logger.critical(f"[{self.blockchain_name}] Falha ao obter bloco inicial: {e}")
            return

        logger.info(f"[{self.blockchain_name}] Conectado. Começando a monitorar a partir do bloco {last_block}.")
        
        while True:
            try:
                current_block = await asyncio.to_thread(self.w3.eth.get_block_number)
                if current_block > last_block:
                    logger.info(f"[{self.blockchain_name}] Novos blocos: {last_block + 1} -> {current_block}")
                    
                    # Limita o número de blocos para evitar sobrecarga se ficar muito tempo offline
                    if current_block - last_block > 20:
                        logger.warning(f"[{self.blockchain_name}] Muitos blocos acumulados. Pulando para os últimos 20.")
                        last_block = current_block - 20

                    tasks = [self.process_block(block_num) for block_num in range(last_block + 1, current_block + 1)]
                    await asyncio.gather(*tasks)
                    last_block = current_block
                
                await asyncio.sleep(self.config["POLL_INTERVAL"])
                
            except Exception as e: 
                logger.error(f"[{self.blockchain_name}] ERRO no loop principal: {e}. Reiniciando em 10s...")
                await asyncio.sleep(10)