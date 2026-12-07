import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../models/catalogo.dart';
import '../models/questao.dart';
import '../services/questao_service.dart';
import '../services/traducao.dart';
import '../widgets/aviso.dart';

// Uma tela só para cadastrar e para editar uma questão. A alternativa certa e o
// componente curricular são escolhas de uma lista fechada (RN-10); o conteúdo é
// opcional. Na questão nova, a tela pergunta à API o número e o componente que a
// divisão do simulado dá a ela: se a divisão responde, o componente aparece
// pronto, sem escolha; se não, o professor escolhe.
class QuestaoFormularioScreen extends StatefulWidget {
  const QuestaoFormularioScreen({super.key, required this.simuladoId, this.questao});

  final int simuladoId;

  // A questão a editar; null é uma questão nova.
  final Questao? questao;

  @override
  State<QuestaoFormularioScreen> createState() => _QuestaoFormularioScreenState();
}

class _QuestaoFormularioScreenState extends State<QuestaoFormularioScreen> {
  final chave = GlobalKey<FormState>();
  final conteudo = TextEditingController();
  String? alternativa;
  String? componente;
  bool salvando = false;
  String? erro;
  // A resposta da API sobre a questão nova (o número e o componente herdado).
  // Fica null enquanto a pergunta não volta, e também na edição.
  ProximaQuestao? proxima;

  @override
  void initState() {
    super.initState();
    final questao = widget.questao;
    if (questao != null) {
      alternativa = questao.alternativaCorreta;
      componente = questao.componente;
      conteudo.text = questao.conteudo ?? '';
    } else {
      perguntarAProxima();
    }
  }

  // O componente que a divisão do simulado dá à questão nova; null: escolher.
  String? get herdado => proxima?.componente;

  Future<void> perguntarAProxima() async {
    final servico = context.read<QuestaoService>();
    try {
      final resposta = await servico.proxima(widget.simuladoId);
      if (!mounted) return;
      setState(() => proxima = resposta);
    } on ErroDeApi {
      // Se a pergunta falhar, a tela não trava: o campo de escolha fica, e a
      // API confere tudo de novo no Salvar.
    }
  }

  Future<void> salvar() async {
    if (!chave.currentState!.validate()) {
      return;
    }
    setState(() {
      salvando = true;
      erro = null;
    });
    final servico = context.read<QuestaoService>();
    try {
      if (widget.questao == null) {
        // Com o componente herdado, ele vai como null: quem decide continua
        // sendo a API, pela divisão do simulado (RN-25). A tela só mostrou.
        await servico.criar(widget.simuladoId, alternativa!, herdado == null ? componente : null, conteudo.text);
      } else {
        await servico.atualizar(widget.simuladoId, widget.questao!.id, alternativa!, componente!, conteudo.text);
      }
    } on ErroDeApi catch (e) {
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
    avisar(context, 'Questão salva');
    Navigator.pop(context, true);
  }

  @override
  void dispose() {
    conteudo.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final editando = widget.questao != null;
    return Scaffold(
      appBar: AppBar(
        title: Text(
          editando
              ? 'Editar questão ${widget.questao!.numero}'
              // O número aparece assim que a API responde.
              : (proxima == null ? 'Nova questão' : 'Nova questão ${proxima!.numero}'),
        ),
      ),
      body: Center(
        child: SingleChildScrollView(
          child: Container(
            constraints: const BoxConstraints(maxWidth: 400),
            padding: const EdgeInsets.all(24),
            child: Form(
              key: chave,
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  // A divisão respondeu: o componente aparece pronto, só para ler.
                  if (herdado != null)
                    InputDecorator(
                      decoration: const InputDecoration(
                        labelText: 'Componente curricular',
                        helperText: 'Pela divisão do simulado',
                        border: OutlineInputBorder(),
                      ),
                      child: Text(herdado!),
                    )
                  else
                    DropdownButtonFormField<String>(
                      initialValue: componente,
                      isExpanded: true,
                      decoration: const InputDecoration(
                        labelText: 'Componente curricular',
                        border: OutlineInputBorder(),
                      ),
                      items: [
                        for (final nome in disciplinas) DropdownMenuItem(value: nome, child: Text(nome)),
                      ],
                      onChanged: (valor) => componente = valor,
                      validator: (valor) => valor == null ? 'Escolha o componente curricular' : null,
                    ),
                  const SizedBox(height: 16),
                  DropdownButtonFormField<String>(
                    initialValue: alternativa,
                    decoration: const InputDecoration(
                      labelText: 'Alternativa certa',
                      border: OutlineInputBorder(),
                    ),
                    items: [
                      for (final letra in alternativas) DropdownMenuItem(value: letra, child: Text(letra)),
                    ],
                    onChanged: (valor) => alternativa = valor,
                    validator: (valor) => valor == null ? 'Escolha a alternativa certa' : null,
                  ),
                  const SizedBox(height: 16),
                  TextFormField(
                    controller: conteudo,
                    maxLines: 3,
                    decoration: const InputDecoration(
                      labelText: 'Conteúdo (opcional)',
                      border: OutlineInputBorder(),
                    ),
                  ),
                  if (erro != null) ...[
                    const SizedBox(height: 16),
                    Text(erro!, textAlign: TextAlign.center, style: const TextStyle(color: Colors.red)),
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
