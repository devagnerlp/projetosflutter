"""A conta da correcao, e mais nada.

Uma funcao que recebe valores e devolve a resposta: sem banco, sem HTTP, sem
`print`. Quem busca os dados e' o service; aqui so' se confere e se conta.
Por isso ela se testa com listas e dicionarios, sem montar nada.
"""

NOTA_MAXIMA = 10


def calcular_resultado(gabarito, marcadas):
    """Compara o gabarito com o que o aluno marcou.

    gabarito: lista de (numero_questao, alternativa_correta, componente).
    marcadas: dict {numero_questao: alternativa_marcada}. Questao em branco
              (sem chave no dict) conta como erro.

    Devolve total_questoes, total_acertos, nota (0 a 10, duas casas), os
    acertos por componente curricular (RN-20), na ordem em que aparecem, e a
    lista questao por questao: o que era certo, o que foi marcado (None se em
    branco) e se acertou. E' a lista que o app usa para pintar cada questao.
    """
    por_componente = {}
    total_acertos = 0
    questoes = []
    for numero, correta, componente in sorted(gabarito, key=lambda q: q[0]):
        # setdefault: pega os contadores do componente, e cria zerados se e' a
        # primeira questao dele.
        contadores = por_componente.setdefault(componente, {"acertos": 0, "total": 0})
        contadores["total"] += 1
        marcada = marcadas.get(numero)
        acertou = marcada == correta
        if acertou:
            contadores["acertos"] += 1
            total_acertos += 1
        questoes.append(
            {"numero_questao": numero, "correta": correta, "marcada": marcada, "acertou": acertou}
        )

    total_questoes = len(gabarito)
    nota = round(total_acertos / total_questoes * NOTA_MAXIMA, 2) if total_questoes else 0.0
    return {
        "total_questoes": total_questoes,
        "total_acertos": total_acertos,
        "nota": nota,
        "acertos_por_componente": [
            {"componente": nome, **contadores}
            for nome, contadores in por_componente.items()
        ],
        "questoes": questoes,
    }
