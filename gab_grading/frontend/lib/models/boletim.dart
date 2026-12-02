import 'resultado.dart';

// Uma turma já corrigida num simulado, como a API devolve em
// GET /simulados/{id}/turmas/: quantos alunos dela já têm respostas, de quantos.
class TurmaCorrigida {
  TurmaCorrigida({required this.id, required this.nome, required this.corrigidos, required this.total});

  final int id;
  final String nome;
  final int corrigidos;
  final int total;

  // {"id": 1, "nome": "3º A", "corrigidos": 12, "total": 35}
  factory TurmaCorrigida.fromJson(Map<String, dynamic> json) {
    return TurmaCorrigida(
      id: json['id'],
      nome: json['nome'],
      corrigidos: json['corrigidos'],
      total: json['total'],
    );
  }
}

// Uma linha do boletim da turma: o aluno e o resultado dele no simulado. O
// resultado é null quando o aluno ainda não tem respostas (não foi corrigido).
class LinhaDoBoletim {
  LinhaDoBoletim({required this.alunoId, required this.nome, this.resultado});

  final int alunoId;
  final String nome;
  final Resultado? resultado;

  // {"aluno_id": 1, "nome": "Bruno", "resultado": {...} ou null}
  factory LinhaDoBoletim.fromJson(Map<String, dynamic> json) {
    final resultado = json['resultado'];
    return LinhaDoBoletim(
      alunoId: json['aluno_id'],
      nome: json['nome'],
      resultado: resultado == null ? null : Resultado.fromJson(resultado),
    );
  }
}
