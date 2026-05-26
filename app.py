from flask import Flask, render_template, jsonify
import random
from automato import ControladorAutomato, Estado, Evento

app = Flask(__name__)

jogo = {
    "unidade": {
        "x": 100,
        "y": 300,
        "hp": 100,
        "controlador": ControladorAutomato(),
        "ouro_coletado": 0
    },
    "inimigo": {
        "x": 700,
        "y": 500,
        "ativo": False,
        "timer_resurgir": 0,
        "velocidade": 8
    },
    "recurso": {"x": 600, "y": 150},
    "base": {"x": 80, "y": 450},
    "deposito": {"x": 140, "y": 400},  
    "ouro_total_banco": 0,             
    "ultimo_log": "Simulação inicializada. Unidade em IDLE.",
    "range_deteccao": 200  
}

@app.route('/')
def index():
    return render_template('index.html')


@app.route('/api/config/range/<int:novo_range>', methods=['POST'])
def mudar_range(novo_range):
    jogo["range_deteccao"] = novo_range
    jogo["ultimo_log"] = f"⚙️ Configuração alterada! Novo campo de visão: {novo_range}px"
    return jsonify({"status": "sucesso", "range": novo_range})

@app.route('/api/config/mover_mina', methods=['POST'])
def mover_mina_ao_vivo():
    jogo["recurso"]["x"] = random.randint(300, 700)
    jogo["recurso"]["y"] = random.randint(100, 400)
    jogo["ultimo_log"] = "⚙️ Configuração alterada! A mina de ouro mudou de lugar!"
    return jsonify({"status": "sucesso", "nova_mina": jogo["recurso"]})

# ------------------------------------------------

@app.route('/api/tick', methods=['GET'])
def tick():
    u = jogo["unidade"]
    i = jogo["inimigo"]
    r = jogo["recurso"]
    b = jogo["base"]
    d = jogo["deposito"]
    
    estado_atual = u["controlador"].estado_atual
    evento_disparado = None

    # --- 1. SPAWN DE INIMIGOS ---
    if not i["ativo"]:
        i["timer_resurgir"] += 1
        if i["timer_resurgir"] > 15:
            cantos = [(700, 50), (700, 550), (400, 50), (400, 550)]
            i["x"], i["y"] = random.choice(cantos)
            i["ativo"] = True
            i["timer_resurgir"] = 0

    # --- 2. MOVIMENTAÇÃO DO INIMIGO (CAÇA) ---
    if i["ativo"]:
        dx = u["x"] - i["x"]
        dy = u["y"] - i["y"]
        dist_inimigo = (dx**2 + dy**2)**0.5
        if dist_inimigo > 0:
            i["x"] += (dx / dist_inimigo) * i["velocidade"]
            i["y"] += (dy / dist_inimigo) * i["velocidade"]
    else:
        dist_inimigo = 999

    # Distâncias do Soldado até os objetivos
    dist_recurso = ((u["x"] - r["x"])**2 + (u["y"] - r["y"])**2)**0.5
    dist_base = ((u["x"] - b["x"])**2 + (u["y"] - b["y"])**2)**0.5
    dist_deposito = ((u["x"] - d["x"])**2 + (u["y"] - d["y"])**2)**0.5

    
    raio_visao = jogo.get("range_deteccao", 200)

    # --- 3. GATILHOS LFA (SISTEMA DE PRIORIDADES) ---
    
    if u["hp"] <= 30 and estado_atual == Estado.COMBAT:
        evento_disparado = Evento.VIDA_CRITICA
        
    elif estado_atual == Estado.RETREATING and dist_base < 25:
        evento_disparado = Evento.BASE_SEGURA
        u["hp"] = 100
        
    
    elif i["ativo"] and dist_inimigo < raio_visao and estado_atual in [Estado.IDLE, Estado.GATHERING, Estado.DELIVERING]:
        evento_disparado = Evento.INIMIGO_AVISTADO
        
    elif estado_atual == Estado.COMBAT and not i["ativo"]:
        evento_disparado = Evento.INIMIGO_MORTO
        
    elif estado_atual == Estado.GATHERING and u["ouro_coletado"] >= 5:
        evento_disparado = Evento.BOLSA_CHEIA
        
    elif estado_atual == Estado.DELIVERING and dist_deposito < 25:
        evento_disparado = Evento.OURO_ENTREGUE
        jogo["ouro_total_banco"] += u["ouro_coletado"]  # Guarda o ouro no banco
        u["ouro_coletado"] = 0
        
    elif estado_atual == Estado.IDLE and dist_recurso > 20:
        evento_disparado = Evento.RECURSO_AVISTADO

    if evento_disparado:
        _, log_teorico = u["controlador"].transicionar(evento_disparado)
        jogo["ultimo_log"] = log_teorico

    novo_estado = u["controlador"].estado_atual

    if novo_estado == Estado.GATHERING:
        if dist_recurso > 20:
            u["x"] += (r["x"] - u["x"]) * 0.08
            u["y"] += (r["y"] - u["y"]) * 0.08
        else:
            u["ouro_coletado"] += 1
            jogo["ultimo_log"] = f"Minerando ouro... [{u['ouro_coletado']}/5]"
            
    elif novo_estado == Estado.DELIVERING:
        # Move o soldado em direção ao depósito
        u["x"] += (d["x"] - u["x"]) * 0.08
        u["y"] += (d["y"] - u["y"]) * 0.08
        jogo["ultimo_log"] = f"Retornando com carga cheia... Ouro: ({u['ouro_coletado']}/5)"
        
    elif novo_estado == Estado.COMBAT and i["ativo"]:
        if dist_inimigo < 25:
            u["hp"] -= 8
            if u["hp"] < 0: u["hp"] = 0
            if u["hp"] <= 0:
                u["x"], u["y"] = b["x"], b["y"]
                u["hp"] = 100
                u["ouro_coletado"] = 0
                u["controlador"].estado_atual = Estado.IDLE
                i["ativo"] = False
                jogo["ultimo_log"] = "Unidade K.O.! Ouro perdido e ressurgindo na base..."
            elif random.random() > 0.70:  
                i["ativo"] = False
                jogo["ultimo_log"] += " | Inimigo Eliminado!"
        else:
            u["x"] += (i["x"] - u["x"]) * 0.1
            u["y"] += (i["y"] - u["y"]) * 0.1
            
    elif novo_estado == Estado.RETREATING:
        u["x"] += (b["x"] - u["x"]) * 0.12
        u["y"] += (b["y"] - u["y"]) * 0.12
        if dist_base < 25:
            u["hp"] = 100  

    return jsonify({
        "unidade": {"x": int(u["x"]), "y": int(u["y"]), "hp": u["hp"], "estado": novo_estado.value, "carga": u["ouro_coletado"]},
        "inimigo": {"x": int(i["x"]), "y": int(i["y"]), "ativo": i["ativo"]},
        "recurso": r,
        "base": b,
        "deposito": d,
        "ouro_banco": jogo["ouro_total_banco"],
        "log": jogo["ultimo_log"]
    })

if __name__ == '__main__':
    app.run(debug=True)