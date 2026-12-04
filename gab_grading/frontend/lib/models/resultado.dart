// Os acertos de um aluno em um componente curricular (RN-20).
class AcertosDoComponente {
  AcertosDoComponente({
    required this.componente,
    required this.acertos,
    required this.total,
  });

  final String componente;
  final int acertos;
  final int total;

  factory AcertosDoComponente.fromJson(Map<String, dynamic> json) {
    return AcertosDoComponente(
      componente: json['componente'],
      acertos: json['acertos'],
      total: json['total'],
    );
  }
}

// Uma questão corrigida: a letra certa, a que o aluno marcou (null se ficou em
// branco) e se acertou. Quem compara é a API; o app só lê o acertou e pinta.
class CorrecaoDaQuestao {
  CorrecaoDaQuestao({
    required this.numero,
    required this.correta,
    required this.marcada,
    required this.acertou,
  });

  final int numero;
  final String correta;
  final String? marcada;
  final bool acertou;

  factory CorrecaoDaQuestao.fromJson(Map<String, dynamic> json) {
    return CorrecaoDaQuestao(
      numero: json['numero_questao'],
      correta: json['correta'],
      marcada: json['marcada'],
      acertou: json['acertou'],
    );
  }
}

// A correção de um aluno em um simulado, como a API a calcula.
class Resultado {
  Resultado({
    required this.totalQuestoes,
    required this.totalAcertos,
    required this.nota,
    required this.porComponente,
    this.questoes = const [],
  });

  final int totalQuestoes;
  final int totalAcertos;
  final double nota; // de 0 a 10
  final List<AcertosDoComponente> porComponente;
  // Questão por questão, em ordem de número.
  final List<CorrecaoDaQuestao> questoes;

  // A nota como a pessoa lê, com vírgula e duas casas: 6,67.
  String get notaEscrita => nota.toStringAsFixed(2).replaceAll('.', ',');

  factory Resultado.fromJson(Map<String, dynamic> json) {
    return Resultado(
      totalQuestoes: json['total_questoes'],
      totalAcertos: json['total_acertos'],
      // O JSON pode trazer 10 ou 10.0: num cobre os dois.
      nota: (json['nota'] as num).toDouble(),
      porComponente: [
        for (final item in json['acertos_por_componente'])
          AcertosDoComponente.fromJson(item),
      ],
      questoes: [
        // ?? []: uma API antiga, sem a lista, não quebra o app.
        for (final item in json['questoes'] ?? []) CorrecaoDaQuestao.fromJson(item),
      ],
    );
  }
}
