import json
from hexbytes import HexBytes

# Metadados estáticos para cada rede (Nome DEVE corresponder ao prefixo no .env)
NETWORK_METADATA = {
    "ETHEREUM": {
        "EXPLORER_URL": "https://etherscan.io/tx/",
        "NATIVE_SYMBOL": "ETH",
        "POLL_INTERVAL": 12,
        "WETH_ADDRESS": "0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2"
    },
    "BASE": {
        "EXPLORER_URL": "https://basescan.org/tx/",
        "NATIVE_SYMBOL": "ETH",
        "POLL_INTERVAL": 2,
        "WETH_ADDRESS": "0x4200000000000000000000000000000000000006"
    },
    # Adicione o bloco de código abaixo
    "ABSTRACT": {
        "EXPLORER_URL": "https://abscan.org/tx/",
        "NATIVE_SYMBOL": "ETH",
        "POLL_INTERVAL": 2, # Intervalo de polling em segundos
        "WETH_ADDRESS": "0x4300000000000000000000000000000000000004" # Exemplo, confirmar endereço WETH oficial se necessário
    }
}

# Assinaturas de eventos globais
EVENT_HEX = {
    "SWAP_V2": HexBytes('0xd78ad95fa46c994b6551d0da85fc275fe613ce37657fb8d5e3d130840159d822'),
    "SWAP_V3": HexBytes('0xc42079f94a6350d7e6235f29174924f928cc2ac818eb64fed8004e115fbcca67'),
    "TRANSFER": HexBytes('0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef'),
    "APPROVAL": HexBytes('0x8c5be1e5ebec7d5bd14f71427d1e84f3dd0314c0f7b2291e5b200ac8c7c3b925'),
    "DEPOSIT_WETH": HexBytes('0xe1fffcc4923d04b559f4d29a8bfc6cda04eb5b0d3c460751c2402c5c5cc9109c'),
    "WITHDRAWAL_WETH": HexBytes('0x7fcf532c15f0a6db0bd6d0e038bea71d30d808c7d98cb3bf7268a95bf5081b65')
}

# ABIs
POOL_ABI = json.loads('[{"inputs":[],"name":"token0","outputs":[{"internalType":"address","name":"","type":"address"}],"stateMutability":"view","type":"function"},{"inputs":[],"name":"token1","outputs":[{"internalType":"address","name":"","type":"address"}],"stateMutability":"view","type":"function"}]')
ERC_GENERIC_ABI = json.loads('[{"constant":true,"inputs":[],"name":"symbol","outputs":[{"name":"","type":"string"}],"payable":false,"stateMutability":"view","type":"function"},{"constant":true,"inputs":[],"name":"decimals","outputs":[{"name":"","type":"uint8"}],"payable":false,"stateMutability":"view","type":"function"},{"constant":true,"inputs":[],"name":"name","outputs":[{"name":"","type":"string"}],"payable":false,"stateMutability":"view","type":"function"}]')

# Endereço Zero para identificar Mints
ZERO_ADDRESS = "0x0000000000000000000000000000000000000000"