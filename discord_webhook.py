import os
import logging
import requests
from datetime import datetime, timezone

# Configuração de logging para este módulo
logger = logging.getLogger(__name__)

def format_bignumber(bignumber: float) -> str:
    """Formata números grandes com sufixos K, M, B, T."""
    if bignumber is None or bignumber == 0:
        return "0.00"
    
    units = ["", "K", "M", "B", "T"]
    unit_index = 0
    
    while abs(bignumber) >= 1000 and unit_index < len(units) - 1:
        bignumber /= 1000.0
        unit_index += 1
        
    if abs(bignumber) >= 1:
        return f"{bignumber:.2f}{units[unit_index]}"
    return f"{bignumber:.4f}{units[unit_index]}"

def get_emoji_swap_id(swap_id: int) -> str:
    """Retorna um emoji numérico para identificar a ordem dos swaps."""
    emojis = {
        1: "1️⃣", 2: "2️⃣", 3: "3️⃣", 4: "4️⃣", 5: "5️⃣",
        6: "6️⃣", 7: "7️⃣", 8: "8️⃣", 9: "9️⃣", 10: "🔟"
    }
    return emojis.get(swap_id, "➡️")

def format_swap_embed(payload: dict) -> dict:
    """Formata o embed para eventos de SWAP."""
    maker_address = payload.get('maker', 'N/A')
    short_address = f"{maker_address[:6]}...{maker_address[-4:]}"
    network = payload.get('network', 'N/A')
    tx_link = payload.get('tx_link', '#')
    
    description = (
        f"**Rede:** {network}\n"
        f"**Maker:** [`{short_address}`](https://debank.com/profile/{maker_address})\n"
        f"**Transação:** [`Ver no Explorer`]({tx_link})"
    )
    
    embed = {
        "author": {
            "name": "🔄 Swap Detectado",
            "icon_url": "https://cdn-icons-png.flaticon.com/512/189/189665.png" # Ícone de troca genérico
        },
        "description": description,
        "color": 0x3498DB, # Azul
        "fields": [],
        "footer": {
            "text": f"Tracker Bot • {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}",
            "icon_url": "https://i.imgur.com/wSTFkRM.png"
        }
    }
    
    for i, swap in enumerate(payload.get('swaps', []), 1):
        emoji_id = get_emoji_swap_id(i)
        token_in = swap.get('token_in', '?')
        token_out = swap.get('token_out', '?')
        amt_in = format_bignumber(swap.get('amount_in', 0))
        amt_out = format_bignumber(swap.get('amount_out', 0))
        chart_link = swap.get('chart_link', '#')
        
        field_name = f"{emoji_id} Swap {i}"
        field_value = (
            f"🔴 **Vendeu:** `{amt_in}` **{token_in}**\n"
            f"🟢 **Comprou:** `{amt_out}` **{token_out}**\n"
            f"📊 [Gráfico]({chart_link})"
        )
        embed["fields"].append({"name": field_name, "value": field_value, "inline": False})
        
    return embed

def format_generic_embed(payload: dict) -> dict:
    """Formata o embed para eventos genéricos (Transferências, Mints, etc)."""
    maker_address = payload.get('maker', 'N/A')
    short_address = f"{maker_address[:6]}...{maker_address[-4:]}"
    action_type = payload.get('action_type', "Atividade Desconhecida")
    network = payload.get('network', 'N/A')
    tx_link = payload.get('tx_link', '#')
    
    # Configurações visuais por tipo de ação
    action_details = {
        "WRAP DE ETH": ("🔄 Wrap de ETH", 0x95A5A6, "https://cdn-icons-png.flaticon.com/512/2942/2942944.png"),
        "UNWRAP DE WETH": ("↩️ Unwrap de WETH", 0x95A5A6, "https://cdn-icons-png.flaticon.com/512/2942/2942888.png"),
        "MINT": ("✨ Mint Realizado", 0x00BFFF, "https://cdn-icons-png.flaticon.com/512/8146/8146003.png"),
        "ENVIO DE TOKEN": ("💸 Envio de Token", 0xFFA500, "https://cdn-icons-png.flaticon.com/512/2521/2521766.png"),
        "RECEBIMENTO DE TOKEN": ("💰 Recebimento de Token", 0x2ECC71, "https://cdn-icons-png.flaticon.com/512/2521/2521766.png"),
        "ENVIO DE NFT": ("🖼️ Envio de NFT", 0xFFA500, "https://cdn-icons-png.flaticon.com/512/6298/6298358.png"),
        "RECEBIMENTO DE NFT": ("🎁 Recebimento de NFT", 0x2ECC71, "https://cdn-icons-png.flaticon.com/512/6298/6298358.png"),
        "ENVIO DE ETH": ("💸 Envio de ETH", 0xFFA500, "https://cdn-icons-png.flaticon.com/512/6001/6001368.png"),
        "RECEBIMENTO DE ETH": ("💰 Recebimento de ETH", 0x2ECC71, "https://cdn-icons-png.flaticon.com/512/6001/6001368.png"),
        "APROVAÇÃO DE TOKEN": ("✅ Aprovação de Token", 0xF1C40F, "https://cdn-icons-png.flaticon.com/512/148/148767.png"),
        "CRIAÇÃO DE CONTRATO": ("📝 Criação de Contrato", 0x9B59B6, "https://cdn-icons-png.flaticon.com/512/1006/1006363.png"),
        "INTERAÇÃO COM CONTRATO": ("⚙️ Interação com Contrato", 0x7F8C8D, "https://cdn-icons-png.flaticon.com/512/2103/2103633.png")
    }
    
    title, color, icon_url = action_details.get(action_type, (action_type, 0x808080, "https://i.imgur.com/wSTFkRM.png"))

    embed = {
        "author": {
            "name": title,
            "icon_url": icon_url
        },
        "color": color,
        "url": tx_link,
        "fields": [
            {
                "name": "👤 Carteira Monitorada",
                "value": f"[`{short_address}`](https://debank.com/profile/{maker_address})",
                "inline": True
            },
            {
                "name": "🌐 Rede",
                "value": network,
                "inline": True
            },
            {
                "name": "📄 Detalhes",
                "value": payload.get('description', "Nenhuma descrição disponível."),
                "inline": False
            },
             {
                "name": "🔗 Links",
                "value": f"[Ver Transação no Explorer]({tx_link})",
                "inline": False
            }
        ],
        "footer": {
            "text": f"Tracker Bot • {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}",
            "icon_url": "https://i.imgur.com/wSTFkRM.png"
        }
    }
    return embed

def send_discord_notification(payload: dict):
    """Envia a notificação formatada para o webhook do Discord."""
    webhook_url = os.getenv("DISCORD_WEBHOOK_URL")
    
    if not webhook_url:
        logger.warning("DISCORD_WEBHOOK_URL não configurada. Notificação ignorada.")
        return
        
    if not payload or not payload.get('action_type'):
        logger.warning("Payload vazio ou sem action_type. Notificação ignorada.")
        return
    
    logger.info(f"Preparando notificação Discord: {payload.get('action_type')}")
    
    try:
        if payload.get('action_type') == "SWAP":
            embed_data = format_swap_embed(payload)
        else:
            embed_data = format_generic_embed(payload)
            
        response = requests.post(
            webhook_url,
            json={"embeds": [embed_data]},
            headers={'Content-Type': 'application/json'},
            timeout=10
        )
        response.raise_for_status()
        logger.info("Notificação enviada com sucesso!")
        
    except requests.exceptions.RequestException as e:
        logger.error(f"Falha ao enviar mensagem para o Discord: {e}")