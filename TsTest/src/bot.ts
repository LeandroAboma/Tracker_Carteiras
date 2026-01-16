import { ethers } from "ethers";
import { ERC20_ABI, EVENT_SIGNATURES, ZERO_ADDRESS } from "./constants";
import { sendDiscordNotification } from "./discord";

const TOKEN_INFO_CACHE: Record<string, any> = {};

export class TransactionAnalyser {
    private provider: ethers.JsonRpcProvider;
    private networkName: string;
    private networkConfig: any;
    private walletsToTrack: Set<string>;

    constructor(networkName: string, httpRpcUrl: string, walletsToTrack: string[], networkConfig: any) {
        this.networkName = networkName;
        this.provider = new ethers.JsonRpcProvider(httpRpcUrl, undefined, { staticNetwork: true });
        this.networkConfig = networkConfig;
        this.walletsToTrack = new Set(walletsToTrack.map(w => w.toLowerCase()));
        console.log(`[${this.networkName}] Analisador iniciado para ${this.walletsToTrack.size} carteira(s).`);
    }

    private async getTokenInfo(address: string) {
        if (TOKEN_INFO_CACHE[address]) return TOKEN_INFO_CACHE[address];
        try {
            const contract = new ethers.Contract(address, ERC20_ABI, this.provider);
            const [name, symbol, decimals] = await Promise.all([
                contract.name().catch(() => null),
                contract.symbol().catch(() => null),
                contract.decimals().catch(() => 18)
            ]);
            const info = { name, symbol, decimals: Number(decimals) };
            TOKEN_INFO_CACHE[address] = info;
            return info;
        } catch (error) {
            TOKEN_INFO_CACHE[address] = {};
            return {};
        }
    }
    
    private getDisplayName(tokenInfo: any, address: string): string {
        if (!tokenInfo) return address;
        const { name, symbol } = tokenInfo;
        if (name && symbol) return `${name} (${symbol})`;
        return name || symbol || address;
    }

    private async analyzeTransaction(tx: ethers.TransactionResponse, receipt: ethers.TransactionReceipt) {
        const payload = {
            network: this.networkName, maker: tx.from,
            tx_link: `${this.networkConfig.EXPLORER_URL}${tx.hash}`,
            action_type: "", description: ""
        };

        // Lógica de Análise Hierárquica
        for (const log of receipt.logs) {
            if (log.topics[0] === EVENT_SIGNATURES.TRANSFER && log.topics[1].toLowerCase() === ethers.zeroPadValue(ZERO_ADDRESS, 32).toLowerCase()) {
                const toAddress = ethers.getAddress(ethers.dataSlice(log.topics[2], 12));
                if (this.walletsToTrack.has(toAddress.toLowerCase())) {
                    const isNft = log.topics.length === 4;
                    const tokenInfo = await this.getTokenInfo(log.address);
                    const displayName = this.getDisplayName(tokenInfo, log.address);
                    payload.action_type = "MINT";
                    if(isNft) {
                        const tokenId = ethers.getNumber(log.topics[3]);
                        payload.description = `Mintou **1 NFT #${tokenId}** da coleção \`${displayName}\``;
                    } else {
                        const amount = ethers.formatUnits(log.data, tokenInfo.decimals || 18);
                        payload.description = `Mintou **${parseFloat(amount).toFixed(4)} ${displayName}**`;
                    }
                    await sendDiscordNotification(payload);
                    return;
                }
            }
        }
        
        // Se não for mint, pode ser outra coisa...
        payload.action_type = "INTERAÇÃO COM CONTRATO";
        payload.description = `Carteira interagiu com o contrato \`${tx.to}\``;
        await sendDiscordNotification(payload);
    }

    public async processBlock(blockNumber: number) {
        try {
            // Passo 1: Pega o bloco apenas com os hashes para evitar o erro
            const block = await this.provider.getBlock(blockNumber);
            if (!block) return;

            // Passo 2: Itera sobre os hashes e busca cada transação individualmente
            for (const txHash of block.transactions) {
                try {
                    const tx = await this.provider.getTransaction(txHash);
                    if (!tx) continue;

                    const from = tx.from ? tx.from.toLowerCase() : null;
                    const to = tx.to ? tx.to.toLowerCase() : null;

                    if ((from && this.walletsToTrack.has(from)) || (to && this.walletsToTrack.has(to))) {
                        const receipt = await tx.wait();
                        if (receipt && receipt.status === 1) {
                            await this.analyzeTransaction(tx, receipt);
                        }
                    }
                } catch (error) {
                    // Ignora transações individuais que falham (como as da Abstract)
                    // console.warn(`  ! [${this.networkName}] Aviso: Pulando tx malformada ${txHash}. Erro: ${error.message}`);
                }
            }
        } catch (error) {
            console.error(`  ! [${this.networkName}] ERRO GERAL ao processar o bloco ${blockNumber}:`, error);
        }
    }
}