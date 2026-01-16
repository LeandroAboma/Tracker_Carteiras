import { ethers } from "ethers";

export const NETWORK_METADATA: Record<string, any> = {
    "ETHEREUM": {
        EXPLORER_URL: "https://etherscan.io/tx/",
        NATIVE_SYMBOL: "ETH",
        POLL_INTERVAL: 12, // Segundos
        WETH_ADDRESS: "0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2"
    },
    "BASE": {
        EXPLORER_URL: "https://basescan.org/tx/",
        NATIVE_SYMBOL: "ETH",
        POLL_INTERVAL: 2,
        WETH_ADDRESS: "0x4200000000000000000000000000000000000006"
    },
    // --- SEÇÃO ATUALIZADA ---
    "ABSTRACT": {
        EXPLORER_URL: "https://abscan.org/tx/", // Corrigido
        NATIVE_SYMBOL: "ETH", // Corrigido
        POLL_INTERVAL: 5,
        WETH_ADDRESS: "0x0000000000000000000000000000000000000000" // Placeholder
    }
};

// ... (O resto do arquivo com ABIs e assinaturas de eventos permanece o mesmo)
export const EVENT_SIGNATURES = {
    SWAP_V3: "0xc42079f94a6350d7e6235f29174924f928cc2ac818eb64fed8004e115fbcca67",
    TRANSFER: "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef",
};
export const ERC20_ABI = [
    "function symbol() view returns (string)",
    "function name() view returns (string)",
    "function decimals() view returns (uint8)"
];
export const ZERO_ADDRESS = "0x0000000000000000000000000000000000000000";