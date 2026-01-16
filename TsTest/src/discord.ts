import axios from 'axios';

interface NotificationPayload {
    network: string; maker: string; tx_link: string;
    action_type: string; description: string;
}

export async function sendDiscordNotification(payload: NotificationPayload) {
    const webhookUrl = process.env.DISCORD_WEBHOOK_URL;
    if (!webhookUrl) {
        console.warn("AVISO: DISCORD_WEBHOOK_URL não definida. Pulando notificação.");
        return;
    }

    const { network, maker, tx_link, action_type, description } = payload;
    const shortAddress = `${maker.slice(0, 6)}...${maker.slice(-4)}`;

    const action_details: Record<string, { title: string, color: number }> = {
        "MINT": { title: "✨ Mint", color: 0x00BFFF },
        "ENVIO DE TOKEN": { title: "💸 Envio de Token", color: 0xFFA500 },
        "RECEBIMENTO DE TOKEN": { title: "💰 Recebimento de Token", color: 0x00FF7F },
        "ENVIO DE NFT": { title: "🖼️ Envio de NFT", color: 0xFFA500 },
        "RECEBIMENTO DE NFT": { title: "🎁 Recebimento de NFT", color: 0x00FF7F },
        "ENVIO DE ETH": { title: "💸 Envio de ETH", color: 0xFFA500 },
        "RECEBIMENTO DE ETH": { title: "💰 Recebimento de ETH", color: 0x00FF7F },
        "INTERAÇÃO COM CONTRATO": { title: "⚙️ Interação com Contrato", color: 0x808080 }
    };
    
    const details = action_details[action_type] || { title: action_type, color: 0x808080 };

    const embed = {
        author: { name: "Chain Alert Bot (TS)", icon_url: "https://i.imgur.com/wSTFkRM.png" },
        title: details.title, color: details.color, url: tx_link,
        fields: [
            { name: "Carteira", value: `[${shortAddress}](https://debank.com/profile/${maker})`, inline: false },
            { name: "Descrição", value: description, inline: false }
        ],
        footer: { text: `Rede: ${network} • ${new Date().toUTCString()}` }
    };

    try {
        await axios.post(webhookUrl, { embeds: [embed] });
        console.log(`    -> Notificação enviada para o Discord: ${action_type}`);
    } catch (error) {
        console.error(`[!] Não foi possível enviar a mensagem para o Discord.`);
    }
}