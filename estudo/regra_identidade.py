"""Exercício: a regra de Workload Identity Federation, em miniatura.

Na nuvem, o Google entrega um documento assinado que diz quem é o agente (agente/identidade.py).
A Anthropic confere esse documento com uma regra e só então devolve um acesso curto.
Aqui você escreve essa conferência. A assinatura do Google fica de fora: na vida real ela é conferida antes.
"""

GOOGLE = "https://accounts.google.com"          # quem assina o documento
ANTHROPIC = "https://api.anthropic.com"         # para quem o documento foi feito
AGENTE = "116591352288538509179"                # a única conta que esta regra aceita


def aceitar(documento: dict, agora: int) -> bool:
    """True só se as quatro respostas forem sim.

    documento tem: "iss" (quem assinou), "aud" (para quem é), "sub" (de quem é) e "exp" (quando vence, em segundos).
      1. Foi o Google que assinou?
      2. É para a Anthropic?
      3. É da conta do agente?
      4. Ainda não venceu? (agora precisa ser menor que "exp")
    """
    raise NotImplementedError("Falta escrever aceitar em estudo/regra_identidade.py")
