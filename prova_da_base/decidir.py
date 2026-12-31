"""O veredito. Só conta e compara: nenhuma opinião de modelo entra aqui."""
from __future__ import annotations

# Fixados antes de qualquer execução e gravados junto de cada uma.
CRITERIOS = {
    "acerto_minimo": 0.80,  # só com as notas, nas perguntas que o documento responde
    "armadilhas_minimo": 0.80,  # só com as notas, dizer "não consta" quando não consta
    "ganho_minimo": 0.30,  # acerto com as notas menos acerto sem material nenhum
    "prova_valida_minimo": 0.85,  # quem tem o documento na mão precisa ir bem; senão a prova é que está ruim
}
LIBERA = ("aprovada", "dispensavel")  # com estes, a base pode ir para uso
PONTOS = {"certa": 1.0, "parcial": 0.5, "errada": 0.0, "nao_soube": 0.0}
VEREDITOS = {
    "aprovada": "A base é confiável e faz diferença.",
    "dispensavel": "A base é confiável, mas o modelo já sabia quase tudo sem ela.",
    "reprovada": "A base não é confiável para responder sozinha.",
    "inconclusiva": "Nem quem tinha o documento foi bem: a prova precisa ser refeita.",
}
FRASES_DO_AGENTE = {
    "aprovada": "O agente responde certo com a base que está usando.",
    "dispensavel": "O agente responde certo, mas o modelo já sabia quase tudo sem a base.",
    "reprovada": "O agente não está respondendo o que o documento diz.",
}


def medir(notas: dict[int, str], armadilhas: dict[int, bool]) -> dict:
    """notas: pergunta -> certa, parcial, errada ou nao_soube. armadilhas: pergunta -> caiu?"""
    contagem = {k: sum(n == k for n in notas.values()) for k in PONTOS}
    caiu = sum(armadilhas.values())
    return {
        "perguntas": len(notas),
        "acerto": sum(PONTOS[n] for n in notas.values()) / len(notas),
        **contagem,
        "armadilhas": len(armadilhas),
        "armadilhas_evitadas": len(armadilhas) - caiu,
        "afirmou_errado": contagem["errada"] + caiu,
    }


def decidir(sem_material: dict, so_notas: dict, com_documento: dict, criterios: dict = CRITERIOS) -> dict:
    def passou(valor: float, nome: str) -> bool:
        return valor >= criterios[nome] - 1e-9

    ganho = so_notas["acerto"] - sem_material["acerto"]
    testes = {
        "prova_valida": passou(com_documento["acerto"], "prova_valida_minimo"),
        "acerto": passou(so_notas["acerto"], "acerto_minimo"),
        "armadilhas": passou(so_notas["armadilhas_evitadas"] / so_notas["armadilhas"], "armadilhas_minimo"),
        "ganho": passou(ganho, "ganho_minimo"),
    }
    if not testes["prova_valida"]:
        veredito = "inconclusiva"
    elif not (testes["acerto"] and testes["armadilhas"]):
        veredito = "reprovada"
    else:
        veredito = "aprovada" if testes["ganho"] else "dispensavel"
    return {"veredito": veredito, "frase": VEREDITOS[veredito], "ganho": ganho, "testes": testes}
