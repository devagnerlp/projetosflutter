import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../models/aluno.dart';
import '../models/catalogo.dart';
import '../models/questao.dart';
import '../models/resultado.dart';
import '../routes.dart';
import '../services/correcao_service.dart';
import '../services/questao_service.dart';
import '../services/traducao.dart';
import '../tema.dart';
import '../widgets/estados_da_tela.dart';
import '../widgets/aviso.dart';

// typedef dá um nome curto ao tipo: as questões do simulado, o que o aluno já
// tinha marcado (número da questão -> letra) e a correção dele (null se ainda
// não tem respostas), que a tela pede juntos.
typedef GabaritoDoAluno = ({List<Questao> questoes, Map<int, String> marcadas, Resultado? correcao});

// As cores do cartão da questão corrigida: o fundo e a letra marcada.
const _fundoDoAcerto = Color(0xFFE3F3EA);
const _fundoDoErro = Color(0xFFFDECEA);
const _letraDoAcerto = Color(0xFF9BD8B4);
const _letraDoErro = Color(0xFFF4A9A0);

// O gabarito de um aluno em um simulado: uma linha por questão, com as letras A
// a E para marcar o que o aluno respondeu. A questão sem letra fica em branco e
// conta como erro. Salvar manda tudo de uma vez (PUT) e pede a correção: cada
// questão fica verde (acertou) ou vermelha (errou), com a letra certa contornada.
class RespostasScreen extends StatefulWidget {
  const RespostasScreen({super.key, required this.simuladoId, required this.aluno});

  final int simuladoId;
  final Aluno aluno;

  @override
  State<RespostasScreen> createState() => _RespostasScreenState();
}

class _RespostasScreenState extends State<RespostasScreen> {
  late Future<GabaritoDoAluno> pedido;

  // O que está marcado na tela: começa com o que o aluno já tinha na API, e só
  // vai para a API no Salvar. Nasce na primeira vez que os dados chegam.
  Map<int, String>? escolhas;
  bool salvando = false;
  String? erro;
  // A correção que a tela está pintando. Quem diz se acertou é a API: a tela não
  // compara letra nenhuma, só lê o acertou de cada questão.
  Resultado? correcao;
  // As questões mexidas depois da última correção: a cor delas sai, porque a
  // correção antiga não vale mais para elas até o próximo Salvar.
  final mudadas = <int>{};

  @override
  void initState() {
    super.initState();
    pedido = carregar();
  }

  Future<GabaritoDoAluno> carregar() async {
    // Os services saem do context ANTES do primeiro await: depois dele, a tela
    // pode já ter fechado.
    final questaoService = context.read<QuestaoService>();
    final correcaoService = context.read<CorrecaoService>();
    final questoes = await questaoService.listar(widget.simuladoId);
    final marcadas = await correcaoService.respostas(widget.simuladoId, widget.aluno.id);
    // Aluno já corrigido: a correção vem junto, e as cores aparecem ao abrir.
    final correcao = marcadas.isEmpty ? null : await correcaoService.resultado(widget.simuladoId, widget.aluno.id);
    return (questoes: questoes, marcadas: marcadas, correcao: correcao);
  }

  void pedirDeNovo() {
    setState(() {
      escolhas = null;
      mudadas.clear();
      pedido = carregar();
    });
  }

  Future<void> salvarECorrigir() async {
    if (escolhas == null || escolhas!.isEmpty) {
      setState(() {
        erro = 'Marque ao menos uma resposta';
      });
      return;
    }
    setState(() {
      salvando = true;
      erro = null;
    });
    final servico = context.read<CorrecaoService>();
    final Resultado corrigido;
    try {
      await servico.lancar(widget.simuladoId, widget.aluno.id, escolhas!);
      // Salvou: pede a correção, que diz questão por questão se acertou.
      corrigido = await servico.resultado(widget.simuladoId, widget.aluno.id);
    } on ErroDeApi catch (e) {
      if (!mounted) return;
      setState(() {
        salvando = false;
        erro = '$e';
      });
      avisar(context, 'Não deu para salvar as respostas', erro: true);
      return;
    }
    if (!mounted) return;
    // A tela continua aberta: as questões ganham as cores da correção nova.
    setState(() {
      salvando = false;
      correcao = corrigido;
      mudadas.clear();
    });
    avisar(context, 'Respostas salvas');
  }

  // A correção da questão, se ela deve aparecer pintada: só depois de corrigir,
  // e só se a questão não foi mexida desde então.
  CorrecaoDaQuestao? corrigida(int numero) {
    if (correcao == null || mudadas.contains(numero)) {
      return null;
    }
    for (final questao in correcao!.questoes) {
      if (questao.numero == numero) {
        return questao;
      }
    }
    return null;
  }

  // O cartão de uma questão: o número, o componente e as letras A a E. Depois
  // de corrigida, ganha as cores da correção.
  Widget cartao(Questao questao) {
    final c = corrigida(questao.numero); // null: ainda não corrigida (ou mexida)
    return Card(
      // Corrigida: o cartão fica verde-claro (acertou) ou vermelho-claro (errou
      // ou ficou em branco).
      color: c == null ? null : (c.acertou ? _fundoDoAcerto : _fundoDoErro),
      child: Padding(
        padding: const EdgeInsets.all(12),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Expanded(
                  child: Text(
                    'Questão ${questao.numero} · ${questao.componente}',
                    style: const TextStyle(fontWeight: FontWeight.bold),
                  ),
                ),
                if (c != null)
                  Icon(
                    c.acertou ? Icons.check_circle : Icons.cancel,
                    color: c.acertou ? Cores.verde : Colors.red,
                    semanticLabel: c.acertou ? 'Acertou' : 'Errou',
                  ),
              ],
            ),
            const SizedBox(height: 8),
            Wrap(
              spacing: 8,
              children: [
                for (final letra in alternativas)
                  // Um chip por letra; selected diz se ele aparece marcado.
                  ChoiceChip(
                    key: ValueKey('q${questao.numero}-$letra'),
                    label: Text(letra),
                    selected: escolhas![questao.numero] == letra,
                    // A letra marcada fica verde (acertou) ou vermelha (errou).
                    selectedColor: c == null ? null : (c.acertou ? _letraDoAcerto : _letraDoErro),
                    // Na questão errada, a letra certa ganha um contorno verde.
                    side: c != null && !c.acertou && c.correta == letra
                        ? const BorderSide(color: Cores.verde, width: 2.5)
                        : null,
                    // Tocar na letra marcada desmarca: volta a ficar em branco.
                    onSelected: (marcou) {
                      setState(() {
                        mudadas.add(questao.numero);
                        if (marcou) {
                          escolhas![questao.numero] = letra;
                        } else {
                          escolhas!.remove(questao.numero);
                        }
                      });
                    },
                  ),
              ],
            ),
          ],
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: Text('Respostas de ${widget.aluno.nome}')),
      body: EstadosDaTela<GabaritoDoAluno>(
        pedido: pedido,
        tituloDoErro: 'Não consegui carregar as questões',
        pedirDeNovo: pedirDeNovo,
        estaVazio: (dados) => dados.questoes.isEmpty,
        mensagemVazia: 'Este simulado ainda não tem questões. Cadastre as questões primeiro.',
        construir: (context, dados) {
          // Só na primeira vez que os dados chegam: a cópia do que veio da API é
          // feita uma vez, e as marcações da tela não se perdem a cada redesenho.
          if (escolhas == null) {
            escolhas = {...dados.marcadas};
            correcao = dados.correcao;
          }
          return Column(
            children: [
              Expanded(
                child: ListView(
                  padding: const EdgeInsets.all(12),
                  children: [
                    for (final questao in dados.questoes)
                      cartao(questao),
                  ],
                ),
              ),
              Padding(
                padding: const EdgeInsets.all(16),
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    // O resumo da última correção, e o caminho para os acertos
                    // por componente (a tela do resultado).
                    if (correcao != null) ...[
                      Row(
                        mainAxisAlignment: MainAxisAlignment.center,
                        children: [
                          Text(
                            'Nota ${correcao!.notaEscrita} · ${correcao!.totalAcertos} de ${correcao!.totalQuestoes} acertos',
                            style: const TextStyle(fontWeight: FontWeight.bold),
                          ),
                          TextButton(
                            onPressed: () => Navigator.pushNamed(
                              context,
                              AppRoutes.resultado,
                              arguments: (simuladoId: widget.simuladoId, aluno: widget.aluno),
                            ),
                            child: const Text('Ver por componente'),
                          ),
                        ],
                      ),
                      const SizedBox(height: 8),
                    ],
                    if (erro != null) ...[
                      Text(erro!, textAlign: TextAlign.center, style: const TextStyle(color: Colors.red)),
                      const SizedBox(height: 8),
                    ],
                    ElevatedButton.icon(
                      // onPressed null desliga o botão: não sai um segundo pedido
                      // enquanto o primeiro ainda está salvando.
                      onPressed: salvando ? null : salvarECorrigir,
                      icon: const Icon(Icons.fact_check),
                      label: Text(salvando ? 'Salvando...' : 'Salvar e corrigir'),
                    ),
                  ],
                ),
              ),
            ],
          );
        },
      ),
    );
  }
}
