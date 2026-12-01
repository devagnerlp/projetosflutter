import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../models/catalogo.dart';
import '../models/simulado.dart';
import '../services/simulado_service.dart';
import 'simulados_screen.dart';
import '../widgets/aviso.dart';

// Uma faixa da divisão de área, como a pessoa a preenche: o componente e os
// dois números, de e até. Os números ficam em controllers de texto, como os
// outros campos; só viram int na hora de mandar para a API.
class _LinhaDeFaixa {
  _LinhaDeFaixa({this.componente, String de = '', String ate = ''}) {
    this.de.text = de;
    this.ate.text = ate;
  }

  String? componente;
  final de = TextEditingController();
  final ate = TextEditingController();

  void dispose() {
    de.dispose();
    ate.dispose();
  }
}

// Uma tela só para criar e para editar: sem simulado, cria; com o simulado,
// edita. Os campos e as regras são os mesmos; muda o título da barra, o que
// vem preenchido e o pedido que sai (POST para criar, PATCH para editar).
class FormularioScreen extends StatefulWidget {
  const FormularioScreen({super.key, this.simulado});

  // O simulado a editar, que veio nos arguments; null é um simulado novo.
  final Simulado? simulado;

  @override
  State<FormularioScreen> createState() => _FormularioScreenState();
}

class _FormularioScreenState extends State<FormularioScreen> {
  // A chave do Form: é por ela que o Salvar alcança o formulário e confere
  // todos os campos de uma vez.
  final chave = GlobalKey<FormState>();
  final identificacao = TextEditingController();
  final data = TextEditingController();
  // O número da primeira questão: começa em 1, como a API.
  final primeiraQuestao = TextEditingController(text: '1');
  bool salvando = false;
  String? erro;

  // A divisão de área (RN-25): 'nenhuma', 'faixa' ou 'unica'. A
  // 'lista_explicita' só aparece se o simulado já veio com ela (criada pela
  // API): o app mostra, mas não edita.
  String divisao = 'nenhuma';
  String? componenteUnico;
  final faixas = <_LinhaDeFaixa>[];

  @override
  void initState() {
    super.initState();
    // Editando: os campos já começam com o que o simulado tem.
    final simulado = widget.simulado;
    if (simulado != null) {
      identificacao.text = simulado.identificacao;
      data.text = simulado.dataFormatada;
      primeiraQuestao.text = '${simulado.primeiraQuestao}';
      final dados = simulado.dadosDivisao;
      if (simulado.tipoDivisao == 'faixa' && dados != null) {
        divisao = 'faixa';
        for (final faixa in dados['faixas']) {
          faixas.add(_LinhaDeFaixa(
            componente: faixa['componente'],
            de: '${faixa['inicio']}',
            ate: '${faixa['fim']}',
          ));
        }
      } else if (simulado.tipoDivisao == 'unica' && dados != null) {
        divisao = 'unica';
        componenteUnico = dados['componente'];
      } else if (simulado.tipoDivisao != null) {
        divisao = simulado.tipoDivisao!;
      }
    }
  }

  // Trocar o tipo da divisão: as faixas começam com uma linha em branco, para
  // a pessoa já ter onde escrever.
  void escolherDivisao(String? tipo) {
    setState(() {
      divisao = tipo ?? 'nenhuma';
      if (divisao == 'faixa' && faixas.isEmpty) {
        faixas.add(_LinhaDeFaixa());
      }
    });
  }

  // A divisão como a API espera no JSON: o tipo e os dados daquele tipo. Sem
  // divisão, os dois são null. Os números já passaram pelos validators, por
  // isso o int.parse não falha aqui.
  ({String? tipo, Map<String, dynamic>? dados}) divisaoParaApi() {
    switch (divisao) {
      case 'faixa':
        return (
          tipo: 'faixa',
          dados: {
            'faixas': [
              for (final faixa in faixas)
                {
                  'componente': faixa.componente,
                  'inicio': int.parse(faixa.de.text.trim()),
                  'fim': int.parse(faixa.ate.text.trim()),
                },
            ],
          },
        );
      case 'unica':
        return (tipo: 'unica', dados: {'componente': componenteUnico});
      case 'nenhuma':
        return (tipo: null, dados: null);
      default:
        // A lista explícita, que veio da API: volta como estava.
        return (tipo: widget.simulado!.tipoDivisao, dados: widget.simulado!.dadosDivisao);
    }
  }

  // O calendário é um atalho para escrever a data: o que ele escolhe vai para
  // o mesmo campo de texto, e a regra continua sendo a do validator.
  Future<void> escolherData() async {
    final escolhida = await showDatePicker(
      context: context,
      initialDate: lerData(data.text) ?? DateTime.now(),
      firstDate: DateTime(2000),
      lastDate: DateTime(2100),
    );
    if (escolhida != null) {
      data.text = formatarData(escolhida);
    }
  }

  Future<void> salvar() async {
    // A ponta do app: cada validator confere o seu campo. Se algum devolver
    // uma frase, ela aparece embaixo do campo, e nada vai para a API.
    if (!chave.currentState!.validate()) {
      return;
    }
    setState(() {
      salvando = true;
      erro = null;
    });
    // A ponta da API: ela confere tudo de novo, e pode recusar (422). O
    // service é o SimuladoService, pego uma vez para as duas chamadas abaixo.
    final servico = context.read<SimuladoService>();
    final dia = lerData(data.text)!;
    final divisaoDaApi = divisaoParaApi();
    final primeira = _numero(primeiraQuestao.text)!;
    try {
      if (widget.simulado == null) {
        await servico.criar(
          identificacao.text.trim(),
          dia,
          primeiraQuestao: primeira,
          tipoDivisao: divisaoDaApi.tipo,
          dadosDivisao: divisaoDaApi.dados,
        );
      } else {
        await servico.atualizar(
          widget.simulado!.id,
          identificacao.text.trim(),
          dia,
          primeiraQuestao: primeira,
          tipoDivisao: divisaoDaApi.tipo,
          dadosDivisao: divisaoDaApi.dados,
        );
      }
    } on ErroDeSimulados catch (e) {
      // A tela pode ter fechado durante o await: sem ela, não há onde mostrar.
      if (!mounted) return;
      // A frase da API fica no formulário; o aviso diz que não deu.
      setState(() {
        salvando = false;
        erro = '$e';
      });
      avisar(context, 'Não deu para salvar', erro: true);
      return;
    }
    if (!mounted) return;
    // Deu certo: o aviso verde, e o formulário fecha com true. O aviso
    // continua na tela de quem o abriu.
    avisar(context, 'Simulado salvo');
    Navigator.pop(context, true);
  }

  @override
  void dispose() {
    identificacao.dispose();
    data.dispose();
    primeiraQuestao.dispose();
    for (final faixa in faixas) {
      faixa.dispose();
    }
    super.dispose();
  }

  // O número de uma questão, como a pessoa digitou: inteiro e de 1 para cima.
  // Devolve null se não for.
  int? _numero(String texto) {
    final numero = int.tryParse(texto.trim());
    return (numero != null && numero >= 1) ? numero : null;
  }

  // Uma linha de faixa: o componente, o de e o até, e o X que tira a linha
  // (escondido quando só sobra uma).
  Widget linhaDaFaixa(_LinhaDeFaixa faixa) {
    return Padding(
      padding: const EdgeInsets.only(top: 12),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Expanded(
            flex: 3,
            child: DropdownButtonFormField<String>(
              initialValue: faixa.componente,
              isExpanded: true,
              decoration: const InputDecoration(labelText: 'Componente', border: OutlineInputBorder()),
              items: [for (final nome in disciplinas) DropdownMenuItem(value: nome, child: Text(nome))],
              onChanged: (valor) => faixa.componente = valor,
              validator: (valor) => valor == null ? 'Escolha' : null,
            ),
          ),
          const SizedBox(width: 8),
          Expanded(
            child: TextFormField(
              controller: faixa.de,
              // errorMaxLines: a frase de erro quebra a linha em vez de ser cortada.
              decoration: const InputDecoration(labelText: 'De', errorMaxLines: 2, border: OutlineInputBorder()),
              keyboardType: TextInputType.number,
              validator: (valor) => _numero(valor ?? '') == null ? 'Número' : null,
            ),
          ),
          const SizedBox(width: 8),
          Expanded(
            child: TextFormField(
              controller: faixa.ate,
              decoration: const InputDecoration(labelText: 'Até', errorMaxLines: 2, border: OutlineInputBorder()),
              keyboardType: TextInputType.number,
              validator: (valor) {
                final ate = _numero(valor ?? '');
                if (ate == null) {
                  return 'Número';
                }
                // A mesma regra da API: a faixa não pode terminar antes de começar.
                final de = _numero(faixa.de.text);
                if (de != null && ate < de) {
                  return 'Antes do De';
                }
                return null;
              },
            ),
          ),
          if (faixas.length > 1)
            IconButton(
              tooltip: 'Tirar a faixa',
              icon: const Icon(Icons.close),
              onPressed: () => setState(() {
                faixas.remove(faixa);
                faixa.dispose();
              }),
            ),
        ],
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    // Depois de um F5, o formulário é a primeira tela da pilha: ninguém o
    // abriu, e não há quem receba o true. Aí, ele mostra a lista, como o detalhe.
    if (ModalRoute.of(context)!.isFirst) {
      return const SimuladosScreen();
    }
    final editando = widget.simulado != null;
    return Scaffold(
      appBar: AppBar(title: Text(editando ? 'Editar simulado' : 'Novo simulado')),
      body: Center(
        child: SingleChildScrollView(
          child: Container(
            constraints: const BoxConstraints(maxWidth: 480),
            padding: const EdgeInsets.all(24),
            child: Form(
              key: chave,
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  TextFormField(
                    controller: identificacao,
                    decoration: const InputDecoration(
                      labelText: 'Identificação',
                      border: OutlineInputBorder(),
                    ),
                    validator: (valor) {
                      if ((valor ?? '').trim().isEmpty) {
                        return 'Informe a identificação';
                      }
                      return null;
                    },
                  ),
                  const SizedBox(height: 16),
                  TextFormField(
                    controller: data,
                    decoration: InputDecoration(
                      labelText: 'Data de aplicação (dd/mm/aaaa)',
                      border: const OutlineInputBorder(),
                      suffixIcon: IconButton(
                        tooltip: 'Escolher no calendário',
                        icon: const Icon(Icons.calendar_month),
                        onPressed: escolherData,
                      ),
                    ),
                    keyboardType: TextInputType.datetime,
                    validator: (valor) {
                      if (lerData(valor ?? '') == null) {
                        return 'Informe uma data válida, como 09/11/2025';
                      }
                      return null;
                    },
                  ),
                  const SizedBox(height: 16),
                  TextFormField(
                    controller: primeiraQuestao,
                    decoration: const InputDecoration(
                      labelText: 'Nº da 1ª questão',
                      helperText: 'Como no caderno de prova: o ENEM Dia 2 começa na 91',
                      border: OutlineInputBorder(),
                    ),
                    keyboardType: TextInputType.number,
                    validator: (valor) => _numero(valor ?? '') == null ? 'Informe um número de 1 para cima' : null,
                  ),
                  const SizedBox(height: 16),
                  DropdownButtonFormField<String>(
                    initialValue: divisao,
                    isExpanded: true,
                    decoration: const InputDecoration(
                      labelText: 'Divisão de área',
                      helperText: 'As questões novas herdam o componente da divisão',
                      border: OutlineInputBorder(),
                    ),
                    items: [
                      const DropdownMenuItem(value: 'nenhuma', child: Text('Sem divisão')),
                      const DropdownMenuItem(value: 'faixa', child: Text('Por faixas')),
                      const DropdownMenuItem(value: 'unica', child: Text('Área única')),
                      if (divisao == 'lista_explicita')
                        const DropdownMenuItem(
                          value: 'lista_explicita',
                          child: Text('Lista explícita (definida pela API)'),
                        ),
                    ],
                    onChanged: escolherDivisao,
                  ),
                  if (divisao == 'unica') ...[
                    const SizedBox(height: 12),
                    DropdownButtonFormField<String>(
                      initialValue: componenteUnico,
                      isExpanded: true,
                      decoration: const InputDecoration(
                        labelText: 'Componente do simulado inteiro',
                        border: OutlineInputBorder(),
                      ),
                      items: [for (final nome in disciplinas) DropdownMenuItem(value: nome, child: Text(nome))],
                      onChanged: (valor) => componenteUnico = valor,
                      validator: (valor) => valor == null ? 'Escolha o componente' : null,
                    ),
                  ],
                  if (divisao == 'faixa') ...[
                    for (final faixa in faixas) linhaDaFaixa(faixa),
                    Align(
                      alignment: Alignment.centerLeft,
                      child: TextButton.icon(
                        icon: const Icon(Icons.add),
                        label: const Text('Adicionar faixa'),
                        onPressed: () => setState(() => faixas.add(_LinhaDeFaixa())),
                      ),
                    ),
                  ],
                  if (erro != null) ...[
                    const SizedBox(height: 16),
                    Text(
                      erro!,
                      textAlign: TextAlign.center,
                      style: const TextStyle(color: Colors.red),
                    ),
                  ],
                  const SizedBox(height: 24),
                  ElevatedButton(
                    onPressed: salvando ? null : salvar,
                    child: Text(salvando ? 'Salvando...' : 'Salvar'),
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}
