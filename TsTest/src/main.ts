import * as dotenv from "dotenv";
import * as fs from "fs";
import { ethers } from "ethers";
import { TransactionAnalyser } from "./bot";
import { NETWORK_METADATA } from "./constants";

dotenv.config();

function loadWallets(): string[] {
    console.log("Carregando carteiras do arquivo wallets.txt...");
    try {
        const wallets = fs.readFileSync('wallets.txt', 'utf-8')
            .split('\n').map(line => line.trim()).filter(line => ethers.isAddress(line));
        console.log(`> ${wallets.length} carteira(s) carregada(s).`);
        return wallets;
    } catch (error) {
        console.error("ERRO FATAL: Arquivo 'wallets.txt' não encontrado ou mal formatado."); return [];
    }
}

function loadNetworks(): Record<string, string> {
    console.log("Carregando configurações de rede do arquivo .env...");
    const networks: Record<string, string> = {};
    for (const key in process.env) {
        if (key.endsWith("_URL") && process.env[key]?.startsWith("http")) {
            const networkName = key.replace("_URL", "");
            if (NETWORK_METADATA[networkName] && process.env[key]) {
                networks[networkName] = process.env[key] as string;
                console.log(`> Rede encontrada: ${networkName}`);
            }
        }
    }
    return networks;
}

const sleep = (ms: number) => new Promise(resolve => setTimeout(resolve, ms));

async function startBotInstance(networkName: string, httpRpcUrl: string, wallets: string[]) {
    console.log(`[${networkName}] Iniciando instância do bot (Modo Polling)...`);
    const analyser = new TransactionAnalyser(networkName, httpRpcUrl, wallets, NETWORK_METADATA[networkName]);
    const provider = new ethers.JsonRpcProvider(httpRpcUrl);
    
    let lastBlock = await provider.getBlockNumber();
    console.log(`[${networkName}] Conectado. Começando a monitorar a partir do bloco ${lastBlock}.`);

    while (true) {
        try {
            const currentBlock = await provider.getBlockNumber();
            if (currentBlock > lastBlock) {
                console.log(`\n[${networkName}] Novos blocos: ${lastBlock + 1} -> ${currentBlock}`);
                const blockPromises = [];
                for (let i = lastBlock + 1; i <= currentBlock; i++) {
                    blockPromises.push(analyser.processBlock(i));
                }
                await Promise.all(blockPromises);
                lastBlock = currentBlock;
            }
            await sleep(NETWORK_METADATA[networkName].POLL_INTERVAL * 1000);
        } catch (error) {
            console.error(`[${networkName}] ERRO no loop principal:`, error);
            await sleep(15000);
        }
    }
}

async function main() {
    console.log("=".repeat(30));
    console.log("   Iniciando Chain-Alert Bot (TS Polling)   ");
    console.log("=".repeat(30));

    const wallets = loadWallets();
    const networks = loadNetworks();

    if (wallets.length === 0 || Object.keys(networks).length === 0) {
        console.error("Nenhuma rede ou carteira válida configurada. Encerrando."); return;
    }

    const botPromises = Object.entries(networks).map(([name, url]) => startBotInstance(name, url, wallets));
    await Promise.all(botPromises);
}

main().catch(error => {
    console.error("Erro inesperado no processo principal:", error);
    process.exit(1);
});