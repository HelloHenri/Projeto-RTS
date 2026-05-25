from enum import Enum

class Estado(Enum):
    IDLE = "IDLE"
    GATHERING = "GATHERING"
    COMBAT = "COMBAT"
    RETREATING = "RETREATING"
    DELIVERING = "DELIVERING"  # Novo Estado!

class Evento(Enum):
    RECURSO_AVISTADO = "RECURSO_AVISTADO"
    INIMIGO_AVISTADO = "INIMIGO_AVISTADO"
    INIMIGO_MORTO = "INIMIGO_MORTO"
    VIDA_CRITICA = "VIDA_CRITICA"
    BASE_SEGURA = "BASE_SEGURA"
    BOLSA_CHEIA = "BOLSA_CHEIA"      
    OURO_ENTREGUE = "OURO_ENTREGUE"  

MATRIZ_TRANSICAO = {
    Estado.IDLE: {
        Evento.RECURSO_AVISTADO: Estado.GATHERING,
        Evento.INIMIGO_AVISTADO: Estado.COMBAT
    },
    Estado.GATHERING: {
        Evento.INIMIGO_AVISTADO: Estado.COMBAT,
        Evento.BOLSA_CHEIA: Estado.DELIVERING  
    },
    Estado.DELIVERING: {
        Evento.INIMIGO_AVISTADO: Estado.COMBAT,
        Evento.OURO_ENTREGUE: Estado.IDLE       
    },
    Estado.COMBAT: {
        Evento.INIMIGO_MORTO: Estado.IDLE,
        Evento.VIDA_CRITICA: Estado.RETREATING
    },
    Estado.RETREATING: {
        Evento.BASE_SEGURA: Estado.IDLE
    }
}

class ControladorAutomato:
    def __init__(self):
        self.estado_atual = Estado.IDLE

    def transicionar(self, evento: Evento):
        estado_anterior = self.estado_atual
        if self.estado_atual in MATRIZ_TRANSICAO and evento in MATRIZ_TRANSICAO[self.estado_atual]:
            self.estado_atual = MATRIZ_TRANSICAO[self.estado_atual][evento]
            log = f"δ({estado_anterior.value}, {evento.value}) → {self.estado_atual.value} [ACEITA]"
            return self.estado_atual, log
        else:
            log = f"δ({estado_anterior.value}, {evento.value}) → Erro/Indefinido [REJEITA]"
            return self.estado_atual, log