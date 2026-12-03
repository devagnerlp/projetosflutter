// O nome de cada tela, num lugar só. As telas navegam por estes nomes
// (Navigator.pushNamed(context, AppRoutes.simulados)), e o main.dart diz qual
// tela cada nome monta. Errar um nome digitado vira erro de compilação, e não
// uma tela que não abre.
class AppRoutes {
  static const login = '/login';
  static const cadastro = '/cadastro';
  static const inicio = '/inicio';
  static const simulados = '/simulados';
  static const simulado = '/simulado'; // o detalhe de UM simulado
  static const formulario = '/formulario'; // criar ou editar um simulado
  static const questoes = '/questoes'; // as questões de um simulado
  static const questaoFormulario = '/questao-formulario'; // criar ou editar uma questão
  static const turmas = '/turmas';
  static const turma = '/turma'; // o detalhe de UMA turma, com os alunos
  static const turmaFormulario = '/turma-formulario'; // criar ou editar uma turma
  static const alunoFormulario = '/aluno-formulario'; // criar ou editar um aluno
  static const correcao = '/correcao'; // corrigir o simulado, turma por turma
  static const respostas = '/respostas'; // lançar as respostas de um aluno
  static const resultado = '/resultado'; // a nota de um aluno
  static const perfil = '/perfil';
}
