import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../models/aluno.dart';
import '../models/boletim.dart';
import '../models/turma.dart';
import '../routes.dart';
import '../services/correcao_service.dart';
import '../services/turma_service.dart';
import '../widgets/estados_da_tela.dart';

// O que a tela precisa para abrir: as turmas já corrigidas neste simulado e
// todas as turmas do usuário (para a caixa suspensa).
typedef TurmasDaCorrecao = ({List<TurmaCorrigida> corrigidas, List<Turma> todas});

// Corrigir um simulado, turma por turma. Em cima, as turmas já corrigidas
// neste simulado; no meio, a caixa suspensa para escolher a turma; embaixo, os
// alunos da turma escolhida, com a nota de cada um (o boletim). O toque no
// aluno abre as respostas dele.
class CorrecaoScreen extends StatefulWidget {
  const CorrecaoScreen({super.key, required this.simuladoId});

  final int simuladoId;

  @override
  State<CorrecaoScreen> createState() => _CorrecaoScreenState();
}

class _CorrecaoScreenState extends State<CorrecaoScreen> {
  late Future<TurmasDaCorrecao> turmas;

  // A turma escolhida (null: nenhuma ainda) e o pedido do boletim dela.
  Turma? turmaEscolhida;
  Future<List<LinhaDoBoletim>>? boletim;

  @override
  void initState() {
    super.initState();
    turmas = carregarTurmas();
  }

  // Os dois pedidos saem juntos, e a tela espera os dois (Future.wait).
  Future<TurmasDaCorrecao> carregarTurmas() async {
    final correcao = context.read<CorrecaoService>();
    final turmaService = context.read<TurmaService>();
    final resultados = await Future.wait([
      correcao.turmasCorrigidas(widget.simuladoId),
      turmaService.listar(),
    ]);
    return (
      corrigidas: resultados[0] as List<TurmaCorrigida>,
      todas: resultados[1] as List<Turma>,
    );
  }

  // Pede tudo de novo: as turmas corrigidas e, se há turma escolhida, o
  // boletim dela. É o que acontece na volta das respostas de um aluno.
  void pedirDeNovo() {
    setState(() {
      turmas = carregarTurmas();
      final turma = turmaEscolhida;
      if (turma != null) {
        boletim = context.read<CorrecaoService>().boletim(widget.simuladoId, turma.id);
      }
    });
  }

  // Escolher a turma, pela caixa suspensa ou pelo toque numa turma corrigida.
  void escolher(Turma turma) {
    setState(() {
      turmaEscolhida = turma;
      boletim = context.read<CorrecaoService>().boletim(widget.simuladoId, turma.id);
    });
  }

  // O toque no aluno abre as respostas dele. O await espera a volta (as
  // respostas abrem o resultado, e voltam): aí, a nota e a turma se atualizam.
  Future<void> abrirAsRespostas(LinhaDoBoletim linha) async {
    final aluno = Aluno(id: linha.alunoId, nome: linha.nome, turmaId: turmaEscolhida!.id);
    await Navigator.pushNamed(
      context,
      AppRoutes.respostas,
      arguments: (simuladoId: widget.simuladoId, aluno: aluno),
    );
    if (!mounted) return;
    pedirDeNovo();
  }

  // A nota como a pessoa lê, com vírgula, como na tela do resultado.
  String escreverNota(double nota) => nota.toStringAsFixed(2).replaceAll('.', ',');

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Corrigir: escolha a turma')),
      body: EstadosDaTela<TurmasDaCorrecao>(
        pedido: turmas,
        tituloDoErro: 'Não consegui carregar as turmas',
        pedirDeNovo: pedirDeNovo,
        estaVazio: (dados) => dados.todas.isEmpty,
        mensagemVazia: 'Cadastre uma turma com alunos (menu Turmas) antes de corrigir.',
        construir: (context, dados) {
          return ListView(
            padding: const EdgeInsets.all(16),
            children: [
              Text('Turmas corrigidas', style: Theme.of(context).textTheme.titleMedium),
              if (dados.corrigidas.isEmpty)
                const Padding(
                  padding: EdgeInsets.symmetric(vertical: 8),
                  child: Text('Nenhuma turma corrigida ainda neste simulado.'),
                ),
              for (final corrigida in dados.corrigidas)
                ListTile(
                  leading: const Icon(Icons.groups),
                  title: Text(corrigida.nome),
                  subtitle: Text('${corrigida.corrigidos} de ${corrigida.total} alunos corrigidos'),
                  trailing: const Icon(Icons.chevron_right),
                  // A turma corrigida é uma das turmas da lista inteira.
                  onTap: () => escolher(dados.todas.firstWhere((t) => t.id == corrigida.id)),
                ),
              const SizedBox(height: 16),
              DropdownButtonFormField<int>(
                // A key muda com a turma escolhida: assim a caixa mostra a
                // turma tocada na lista de cima também.
                key: ValueKey(turmaEscolhida?.id),
                initialValue: turmaEscolhida?.id,
                isExpanded: true,
                decoration: const InputDecoration(
                  labelText: 'Corrigir uma turma',
                  border: OutlineInputBorder(),
                ),
                items: [
                  for (final turma in dados.todas) DropdownMenuItem(value: turma.id, child: Text(turma.nome)),
                ],
                onChanged: (id) => escolher(dados.todas.firstWhere((t) => t.id == id)),
              ),
              if (turmaEscolhida != null) ...[
                const SizedBox(height: 16),
                Text('Alunos de ${turmaEscolhida!.nome}', style: Theme.of(context).textTheme.titleMedium),
                alunosDaTurma(),
              ],
            ],
          );
        },
      ),
    );
  }

  // O boletim da turma escolhida: um aluno por linha, com a nota ou "Sem
  // respostas". Está dentro da lista de cima, por isso o shrinkWrap.
  Widget alunosDaTurma() {
    return FutureBuilder<List<LinhaDoBoletim>>(
      future: boletim,
      builder: (context, snapshot) {
        if (snapshot.connectionState == ConnectionState.waiting) {
          return const Padding(
            padding: EdgeInsets.all(16),
            child: Center(child: CircularProgressIndicator()),
          );
        }
        if (snapshot.hasError) {
          return Text('${snapshot.error}', style: const TextStyle(color: Colors.red));
        }
        final linhas = snapshot.data!;
        if (linhas.isEmpty) {
          return const Padding(
            padding: EdgeInsets.symmetric(vertical: 8),
            child: Text('Esta turma ainda não tem alunos.'),
          );
        }
        return Column(
          children: [
            for (final linha in linhas)
              ListTile(
                leading: const Icon(Icons.person),
                title: Text(linha.nome),
                subtitle: Text(
                  linha.resultado == null
                      ? 'Sem respostas'
                      : 'Nota ${escreverNota(linha.resultado!.nota)} · '
                          '${linha.resultado!.totalAcertos} de ${linha.resultado!.totalQuestoes} acertos',
                ),
                trailing: const Icon(Icons.chevron_right),
                onTap: () => abrirAsRespostas(linha),
              ),
          ],
        );
      },
    );
  }
}
